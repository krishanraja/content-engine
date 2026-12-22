"""Exercise real file operations with the control plane's in-memory piece. No network client."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from post_pack_recovery_test import article, build, fixture, making, pack_review, piece_manifest, send, with_draft  # noqa: E402


def run(request):
    root, piece = Path(request['root']), request['piece']
    out = root / 'packs'
    operation = request['operation']
    if operation == 'evidence':
        total = request['total']
        fixture(root, total)
        return {'article': article(total), 'csv': (root / f'export-{total}.csv').read_text(encoding='utf-8')}
    if operation == 'make':
        total = request['total']
        post = with_draft(fixture(root, total, piece), total, request['qa'], piece)
        result = build.build(post, out, today=request['day'], checked=request['checked'], replace=True)
    elif operation == 'restore':
        result = build.restore_pack(out, request['version'])
    # A second active copy or no active copy fails the drill.
    marker, = out.rglob(build.MANIFEST)
    folder = marker.parent
    if operation == 'preflight':
        plan = send.plan(folder)

        def read(_):
            if request.get('timeout'):
                raise TimeoutError('Synthetic timeout')
            return request['record']
        try:
            send.check_piece(plan, piece, read)
        except send.SendError as error:
            return {'ok': False, 'error': str(error)}
        return {'ok': True, 'files': len(plan)}
    draft = (folder / '0 Publish/manifest.draft.json').read_bytes()
    if operation == 'seal':
        try:
            sealed = piece_manifest.seal(draft, request['press'])
        except piece_manifest.ManifestError as error:
            return {'ok': False, 'error': str(error)}
        return {'ok': True, 'piece': sealed['piece_id']}
    evidence = None
    if 'evidence' in request:
        evidence = root / 'check.json'
        evidence.write_text(json.dumps(request['evidence']), encoding='utf-8')
    report = pack_review.review(folder, evidence=evidence)
    return {'patch': making.pack_patch(folder, piece_id=piece), 'previous': result.get('previous'),
            'passages': [note.passage for note in (report.evidence or [])],
            'status': report.status, 'draft': draft.decode('utf-8'), 'article': (folder / report.current.data['checked_text_path']).read_text(encoding='utf-8').strip()}


if __name__ == '__main__':
    print(json.dumps(run(json.load(sys.stdin.buffer))))
