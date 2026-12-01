"""Add a small, photo-backed catalogue to an existing demo marketplace."""

from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image, ImageOps

from store.models import Category, Inventory, Product, ProductImage, SellerProfile


PHOTO_DIR = Path(settings.BASE_DIR) / 'web' / 'images' / 'demo-photos'
MAX_PHOTO_BYTES = 20 * 1024 * 1024

PHOTO_URLS = {
    'carrots.jpg': 'https://upload.wikimedia.org/wikipedia/commons/c/c8/Carrots.jpg',
    'bananas.jpg': 'https://upload.wikimedia.org/wikipedia/commons/6/69/Banana.png',
    'tomatoes.jpg': 'https://upload.wikimedia.org/wikipedia/commons/2/23/Tomatoes_at_a_market_in_Maracaibo.jpg',
    'coffee.jpg': 'https://upload.wikimedia.org/wikipedia/commons/8/81/CoffeeBeansWhiteBackground.jpg',
    'rice.jpg': 'https://upload.wikimedia.org/wikipedia/commons/1/16/Rice_In_A_Bowl.jpg',
    'potato.jpg': 'https://upload.wikimedia.org/wikipedia/commons/6/6c/Potato12zc.jpg',
    'headset.jpg': 'https://upload.wikimedia.org/wikipedia/commons/2/27/Plantronics_headset.jpg',
    'backpack.jpg': 'https://upload.wikimedia.org/wikipedia/commons/a/a5/Wenger_backpack.jpg',
    'mug.jpg': 'https://upload.wikimedia.org/wikipedia/commons/d/dc/Mug_vs_cup.jpg',
    'chess.jpg': 'https://upload.wikimedia.org/wikipedia/commons/3/33/Dubrovnik_chess_set.jpg',
}

# Name, category slug, seller username, price, stock, description, photo.
PRODUCTS = [
    ('Fresh Carrots (1kg)', 'food-groceries', 'greenbasket', 6000, 40,
     'Fresh carrots for cooking and salads.', 'carrots.jpg'),
    ('Ripe Banana Bunch', 'food-groceries', 'omugga', 8000, 30,
     'A bunch of ripe bananas.', 'bananas.jpg'),
    ('Market Tomatoes (1kg)', 'food-groceries', 'greenbasket', 5000, 45,
     'Ripe tomatoes for sauces and salads.', 'tomatoes.jpg'),
    ('Roasted Coffee Beans (250g)', 'food-groceries', 'omugga', 18000, 25,
     'Roasted whole coffee beans.', 'coffee.jpg'),
    ('Cooked White Rice Bowl', 'food-groceries', 'greenbasket', 9000, 15,
     'A serving of cooked white rice.', 'rice.jpg'),
    ('Potato Plant', 'hardware-tools', 'buildright', 12000, 12,
     'A potato plant for a home garden.', 'potato.jpg'),
    ('Wired Office Headset', 'electronics-tech', 'techhub', 65000, 20,
     'A wired headset for calls.', 'headset.jpg'),
    ('Red Backpack', 'clothing-shoes', 'kitenge', 85000, 18,
     'A red backpack for everyday use.', 'backpack.jpg'),
    ('Mug and Cup Set', 'home-living', 'homecomfort', 32000, 16,
     'A mug and a cup for hot drinks.', 'mug.jpg'),
    ('Classic Chess Set', 'toys-leisure', 'playtime', 75000, 14,
     'A chess board with black and white pieces.', 'chess.jpg'),
]


class Command(BaseCommand):
    help = 'Add photo-backed products to a disposable demo database.'

    def handle(self, *args, **options):
        categories = {
            category.slug: category
            for category in Category.objects.filter(
                slug__in={item[1] for item in PRODUCTS}, is_active=True,
            )
        }
        sellers = {
            seller.user.username: seller
            for seller in SellerProfile.objects.select_related('user').filter(
                user__username__in={item[2] for item in PRODUCTS},
                is_approved=True, is_suspended=False,
                user__is_active=True, user__is_blocked=False,
            )
        }
        missing_categories = sorted({item[1] for item in PRODUCTS} - categories.keys())
        missing_sellers = sorted({item[2] for item in PRODUCTS} - sellers.keys())
        if missing_categories or missing_sellers:
            raise CommandError(
                'Photo demo prerequisites missing or inactive. Run seeddemodata on a '
                'disposable demo database. '
                f'Categories: {", ".join(missing_categories) or "none"}; '
                f'sellers: {", ".join(missing_sellers) or "none"}.'
            )

        for photo, url in PHOTO_URLS.items():
            self._download_photo(photo, url)
        self._create_products(categories, sellers)

    def _download_photo(self, photo, url):
        destination = PHOTO_DIR / photo
        if destination.is_file():
            return
        self.stdout.write(f'Downloading {photo}...')
        try:
            request = Request(url, headers={'User-Agent': 'RukomezaMarketDemo/1.0'})
            with urlopen(request, timeout=30) as response:
                data = response.read(MAX_PHOTO_BYTES + 1)
            if len(data) > MAX_PHOTO_BYTES:
                raise ValueError(f'photo exceeds {MAX_PHOTO_BYTES} bytes')
            with Image.open(BytesIO(data)) as original:
                image = ImageOps.exif_transpose(original)
                if image.mode in ('RGBA', 'LA') or 'transparency' in image.info:
                    image = image.convert('RGBA')
                    background = Image.new('RGB', image.size, 'white')
                    background.paste(image, mask=image.getchannel('A'))
                    image = background
                else:
                    image = image.convert('RGB')
                image.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
                PHOTO_DIR.mkdir(parents=True, exist_ok=True)
                with NamedTemporaryFile(dir=PHOTO_DIR, suffix='.jpg', delete=False) as temporary:
                    temporary_path = Path(temporary.name)
                try:
                    with temporary_path.open('wb') as temporary:
                        image.save(temporary, format='JPEG', quality=85, optimize=True)
                    temporary_path.replace(destination)
                finally:
                    temporary_path.unlink(missing_ok=True)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise CommandError(f'Could not download photo {photo} from {url}: {exc}') from exc

    @transaction.atomic
    def _create_products(self, categories, sellers):
        created = 0
        skipped = []
        for name, category, seller, price, stock, description, photo in PRODUCTS:
            if Product.objects.filter(name=name).exists():
                skipped.append(name)
                continue
            product = Product.objects.create(
                name=name, category=categories[category], seller=sellers[seller],
                price=price, description=description,
            )
            Inventory.objects.create(product=product, stock_quantity=stock)
            ProductImage.objects.create(
                product=product, is_primary=True, alt_text=name,
                external_url=f'{settings.STATIC_URL}images/demo-photos/{photo}',
            )
            created += 1
        self.stdout.write(self.style.SUCCESS(
            f'Photo demo complete: {created} products added, {len(skipped)} existing names skipped.'
        ))
        if skipped:
            self.stdout.write('Skipped without changes: ' + ', '.join(skipped))
