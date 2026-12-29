#!/usr/bin/env python3
"""Bind this fork's update and About links to its actual GitHub repository."""
import argparse
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

def configure(repo, root=ROOT):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or repo.startswith('.'):
        raise ValueError('Expected GitHub owner/repository')
    url = f'https://github.com/{repo}'
    path = root / 'common/src/main/res/values/update_urls.xml'
    path.write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                    '    <string-array name="update_urls">\n'
                    f'        <item>{url}/releases/latest/download/samtube.json</item>\n'
                    '    </string-array>\n</resources>\n')
    keys = {'mobile_about_repo_url': url, 'mobile_about_site_url': url,
            'about_source_code_url': url, 'about_license_url': url + '/blob/main/LICENSE'}
    for folder in [root / 'mobile/src', root / 'common/src']:
        for path in folder.rglob('*.xml'):
            if '/res/values' not in str(path):
                continue
            old = path.read_text()
            text = old
            for key, value in keys.items():
                text = re.sub(r'(<string\b[^>]*name="' + key + r'"[^>]*>).*?(</string>)',
                              lambda m: m[1] + value + m[2], text, flags=re.S)
            if text != old:
                path.write_text(text)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    try:
        configure(args.repo)
    except ValueError as error:
        parser.error(str(error))
