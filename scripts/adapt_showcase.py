from pathlib import Path
import re

for name in ['index', 'about', 'contact', 'services']:
    path = Path('templates/showcase') / f'{name}.html'
    text = path.read_text(encoding='utf-8')
    if '{% load static %}' not in text:
        text = text.replace('<head>', '<head>\n    {% load static %}', 1)
    text = text.replace("{% static 'assets/", "{% static 'showcase/assets/")
    text = re.sub(r'"assets/([^"]+)"', r'"{% static \'showcase/assets/\1\' %}"', text)
    for target, tag in [('index.html', 'home'), ('about.html', 'about'), ('contact.html', 'contact'), ('services.html', 'services')]:
        text = text.replace(f'href="{target}"', f"href=\"{{% url '{tag}' %}}\"")
    path.write_text(text, encoding='utf-8', newline='\n')
    print(name, 'static', text.count('{% static'), 'urls', text.count('{% url'))
