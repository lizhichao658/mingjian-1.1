"""Verify a local cache or fetch the 60 new benchmark rows and validate all hashes."""
from pathlib import Path
import csv,hashlib,sys,json,urllib.request as http
from PIL import Image
import io

def ensure(folder,manifest):
    with manifest.open(encoding='utf8') as f:
        expected={int(r['index']):r for r in csv.DictReader(f)}
    if set(expected)!=set(range(180,240)):raise ValueError('Unexpected manifest')
    folder.mkdir(exist_ok=True,parents=True)
    remote=None
    for index,row in expected.items():
        file=folder/f'{index}.img'
        if file.exists():data=file.read_bytes()
        else:
            if remote is None:
                url='https://datasets-server.huggingface.co/rows?dataset=ComplexDataLab%2FOpenFake&config=core&split=test&offset=180&length=60'
                with http.urlopen(url,timeout=45) as response:
                    remote={x['row_idx']:x['row'] for x in json.load(response)['rows']}
            if remote[index]['label']!=row['label']:raise ValueError('Label drift')
            src=remote[index]['image']['src']
            if not src.startswith('https://'):raise ValueError('Unexpected image location')
            with http.urlopen(src,timeout=35) as response:data=response.read(25000001)
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Hash mismatch at '+str(index))
        Image.open(io.BytesIO(data)).verify()
        if not file.exists():file.write_bytes(data)
    target=folder/'fresh180.csv'
    if target.exists():
        with target.open(encoding='utf8') as f:
            if list(csv.DictReader(f))!=list(expected.values()):raise ValueError('Existing metadata differs')
    else:target.write_bytes(manifest.read_bytes())
    print(len(expected),'verified')

if __name__=='__main__':ensure(Path(sys.argv[1]),Path(__file__).with_name('openfake_180_239.csv'))
