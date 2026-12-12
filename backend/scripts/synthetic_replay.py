"""Offline software regression only. Fixed public synthetic inputs. Never log text."""
import csv, hashlib, io, json, sys, zipfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services import safety_engine as engine

BASE = "https://raw.githubusercontent.com/e2llm/medsynth/main/medsynth/sample_data/ar_EG/"
SOURCES = {
    "synth-check.zip": ("https://synthetichealth.github.io/synthea-sample-data/downloads/synthea_sample_data_csv_apr2020.zip",
                        "4194b18c11eaedcf0d5d5dd448d8ac9661f14381e2ef9f109215dc42266cd38a"),
    "delta.ndjson": (BASE+"medical_delta_visit.ndjson","6a194976a3e4180abbbc9660a8e0807fd62cdb047d14fb361a3d279f837117f2"),
    "tahrir.ndjson": (BASE+"medical_tahrir_visit.ndjson","c3d3d1fd98d4f072f73e60d57207ec860c01fee147edcf9e6d66c134df2a58d5")
}

def replay(folder, download=False):
    for name,(url,digest) in SOURCES.items():
        path = folder / name
        if download:
            with urlopen(url,timeout=90) as response:
                path.write_bytes(response.read(12_000_000))
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Source changed. Review before use: '+name)
    with zipfile.ZipFile(folder/'synth-check.zip') as archive:
        with archive.open('csv/encounters.csv') as f:
            reasons = [r['REASONDESCRIPTION'].strip() for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf8'))]
    assert len(reasons)==53346
    groups = {'Synthea unique nonblank reasons':sorted(set(reasons)-{''})}
    for name,key,size in [('delta','الملخص_الطبي',20),('tahrir','nass',12)]:
        rows=(folder/(name+'.ndjson')).read_text(encoding='utf8').splitlines()
        assert len(rows)==size
        groups[name]=[json.loads(row)[key].strip() for row in rows]
    for label,notes in groups.items():
        counts = Counter()
        for note in notes:
            assert note
            result = engine.assess([],{},[],note)
            padded = engine.assess([],{},[],'  '+note+'\n')
            assert result.state==padded.state and result.state!=engine.MODEL_UNAVAILABLE
            assert result.uncertainty
            assert result.state != engine.LOW_RISK_INFORMATION_ONLY
            counts[result.state]+=1
        print(label,len(notes),dict(counts))

if __name__=='__main__':
    if sys.argv[1:]==['--download']:
        with TemporaryDirectory() as folder:
            replay(Path(folder),True)
    elif len(sys.argv)==2:
        replay(Path(sys.argv[1]))
    else:
        raise SystemExit('Provide --download or a directory of pinned fixtures')
