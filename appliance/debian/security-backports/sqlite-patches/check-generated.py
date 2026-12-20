"""Inspect generated FTS amalgamations; this does not execute SQL."""
from pathlib import Path
import hashlib, json, sys
root,out=map(Path,sys.argv[1:])
required=[
 '#define FTS5_DATA_ZERO_PADDING 8',
 '#define FTS5_DATA_PADDING 20',
 'pConfig->pgsz = MIN(pgsz, (0xFFFF - FTS5_DATA_PADDING));',
 'pIter->nData+FTS5_DATA_ZERO_PADDING',
 'if( iVal<2 || i>n )',
 'p->bDelete = 0;',
 '#define FTS5_CURSOR_PTR "fts5cursor"',
 'sqlite3_value_pointer(argv[0], FTS5_CURSOR_PTR)',
 'sqlite3_result_pointer(pCtx, (void*)pCsr, FTS5_CURSOR_PTR, 0)',
 '|| CsrFlagTest(pCsr, FTS5CSR_EOF)',
 'sqlite3_result_int64(pCtx, pCsr->iSpecial);',
]
files=[root/'fts5.c']
assert files[0].is_file(), 'Expected generated FTS amalgamation is absent'
if (root/'sqlite3.c').is_file():files.append(root/'sqlite3.c')
records=[]
for path in files:
 data=path.read_bytes();text=data.decode()
 missing=[s for s in required if s not in text]
 assert not missing, (path.name,missing)
 records.append({'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'all_corrective_markers':True})
 (out/path.name).write_bytes(data)
(out/'generated-source.json').write_text(json.dumps({'files':records,'debian_mode':'--disable-amalgamation runtime with generated fts5.c; sqlite3.c inspected when generated for tools','limitations':'Marker/source-generation check is additional evidence, not a security test or replacement for source review and binary qualification.'},indent=2)+'\n')
print('GENERATED_FTS_SOURCE_CHECK_PASS')
