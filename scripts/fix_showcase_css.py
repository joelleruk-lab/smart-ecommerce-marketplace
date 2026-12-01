from pathlib import Path

for name in ['index', 'about', 'contact', 'services']:
    path = Path('templates/showcase') / f'{name}.html'
    text = path.read_text(encoding='utf-8')
    broken = (
        "{% static 'showcase/assets/css/style-starter.css' %}\n"
        "    <link rel=\"stylesheet\" href=\"{% static 'showcase/assets/css/showcase-ext.css' %}\">\">"
    )
    fixed = (
        "{% static 'showcase/assets/css/style-starter.css' %}\">\n"
        "    <link rel=\"stylesheet\" href=\"{% static 'showcase/assets/css/showcase-ext.css' %}\">"
    )
    text = text.replace(broken, fixed)
    path.write_text(text, encoding='utf-8', newline='\n')
    for line in text.splitlines():
        if 'style-starter' in line or 'showcase-ext' in line:
            print(name, repr(line))
