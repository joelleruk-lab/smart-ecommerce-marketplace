from pathlib import Path
import re

for name in ['index', 'about', 'contact', 'services']:
    path = Path('templates/showcase') / f'{name}.html'
    text = path.read_text(encoding='utf-8')
    text = re.sub(
        r'<ul class="navbar-nav search-right.*?</ul>',
        "{% include 'showcase/_nav_actions.html' %}",
        text,
        count=1,
        flags=re.S,
    )
    if 'showcase-ext.css' not in text:
        text = text.replace(
            "{% static 'showcase/assets/css/style-starter.css' %}",
            "{% static 'showcase/assets/css/style-starter.css' %}\n    <link rel=\"stylesheet\" href=\"{% static 'showcase/assets/css/showcase-ext.css' %}\">",
            1,
        )
    path.write_text(text, encoding='utf-8', newline='\n')
    print(name, 'include', text.count('_nav_actions'), 'ext', text.count('showcase-ext'))
