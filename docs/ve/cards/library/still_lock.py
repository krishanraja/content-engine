"""Still-only production checks the signed artwork sources without filming either outro."""
import hashlib
import json


def still_only(args, items):
    """A full export, an unknown selection, any video item or motion always takes the original lock path."""
    if not args.carousel_pack or args.motion or not args.items or args.alignment_only or args.check_only or args.phone:
        return False
    return all(items.get(name, {}).get('family') in ('carousel', 'social')
               and not (items[name].get('motion') or {}).get('tracks') for name in args.items)


def inputs(here):
    root = here.parents[3]
    paths = [here / name for name in ('lock.json', 'library.json', 'library.html', 'frame_capture.py',
                                      'encode_motion.py', 'font_metrics.py')]
    paths.extend(here.glob('*.js'))
    fonts = root / 'assets/fonts/makeyourmindup'
    paths.extend(fonts.glob('*.ttf'))
    paths.extend(fonts.glob('*.woff2'))
    result = {}
    for path in sorted(paths):
        data = path.read_bytes()
        if path.suffix not in ('.ttf', '.woff2'):
            data = data.replace(b'\r\n', b'\n')
        result[path.relative_to(root).as_posix()] = hashlib.sha256(data).hexdigest()
    return result


def verify_still_sources(here):
    try:
        expected = json.loads((here / 'still-sources.json').read_text(encoding='utf-8'))['files']
        actual = inputs(here)
    except (OSError, ValueError, KeyError) as exc:
        raise ValueError('STILL SOURCES FAILED: cannot read the signed artwork inputs') from exc
    changed = [name for name in sorted(set(expected) | set(actual)) if actual.get(name) != expected.get(name)]
    if changed:
        raise ValueError('STILL SOURCES FAILED: ' + ', '.join(changed))
