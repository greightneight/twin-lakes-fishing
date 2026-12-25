# Packs every lake picture in app/look/d into one file, so lakes open with no signal after the page has loaded.
import base64,json,pathlib
p=pathlib.Path(__file__).resolve().parent.parent/'app/look'
(p/'lakes.json').write_text('[\n'+',\n'.join(json.dumps([f.stem,base64.b64encode(f.read_bytes()).decode()]) for f in sorted((p/'d').glob('*.png')))+'\n]')
