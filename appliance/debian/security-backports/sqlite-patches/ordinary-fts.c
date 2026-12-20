/* Ordinary, valid-data compatibility only; no malformed or stress inputs. */
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void fail(sqlite3 *db,const char *step){fprintf(stderr,"FAIL %s: %s\n",step,sqlite3_errmsg(db));exit(1);}
static void exec(sqlite3 *db,const char *sql){if(sqlite3_exec(db,sql,0,0,0)!=SQLITE_OK)fail(db,"exec");}
static int scalar(sqlite3 *db,const char *sql){sqlite3_stmt *s=0;int n;if(sqlite3_prepare_v2(db,sql,-1,&s,0)!=SQLITE_OK)fail(db,"prepare");if(sqlite3_step(s)!=SQLITE_ROW)fail(db,"row");n=sqlite3_column_int(s,0);sqlite3_finalize(s);return n;}
static void expect(sqlite3 *db,const char *sql,int n,const char *label){if(scalar(db,sql)!=n)fail(db,label);printf("PASS %s\n",label);}
static void ranked_rows(sqlite3 *db){sqlite3_stmt *s=0;int n=0,rc;if(sqlite3_prepare_v2(db,"SELECT rowid,rank FROM docs WHERE docs MATCH 'alpha' ORDER BY rank",-1,&s,0)!=SQLITE_OK)fail(db,"rank prepare");while((rc=sqlite3_step(s))==SQLITE_ROW){if(sqlite3_column_type(s,1)!=SQLITE_FLOAT)fail(db,"rank value");n++;}if(rc!=SQLITE_DONE||n!=2)fail(db,"rank rows");sqlite3_finalize(s);puts("PASS rank rows and scores");}
static void text_contains(sqlite3 *db,const char *sql,const char *expected,const char *label){sqlite3_stmt *s=0;if(sqlite3_prepare_v2(db,sql,-1,&s,0)!=SQLITE_OK||sqlite3_step(s)!=SQLITE_ROW)fail(db,label);const unsigned char *text=sqlite3_column_text(s,0);if(!text||!strstr((const char*)text,expected))fail(db,label);sqlite3_finalize(s);printf("PASS %s\n",label);}
static void length_aux(const Fts5ExtensionApi *api,Fts5Context *fts,sqlite3_context *ctx,int n,sqlite3_value **v){const char *text=0;int bytes=0;(void)n;(void)v;int rc=api->xColumnText(fts,0,&text,&bytes);if(rc!=SQLITE_OK)sqlite3_result_error_code(ctx,rc);else sqlite3_result_int(ctx,bytes);}
static void copy_database(sqlite3 *dest,sqlite3 *source){sqlite3_backup *b=sqlite3_backup_init(dest,"main",source,"main");if(!b)fail(dest,"backup init");int rc=sqlite3_backup_step(b,-1);int finish=sqlite3_backup_finish(b);if(rc!=SQLITE_DONE||finish!=SQLITE_OK)fail(dest,"backup");}

int main(int argc,char **argv){
 if(argc==2&&!strcmp(argv[1],"--options")){for(int i=0;;i++){const char *s=sqlite3_compileoption_get(i);if(!s)break;puts(s);}return 0;}
 sqlite3 *db=0,*backup=0,*restored=0;
 if(sqlite3_open(":memory:",&db)!=SQLITE_OK)fail(db,"open");
 exec(db,"CREATE VIRTUAL TABLE docs USING fts5(body); INSERT INTO docs(rowid,body) VALUES(1,'alpha beta gamma'),(2,'alpha delta'),(3,'beta gamma');");
 expect(db,"SELECT count(*) FROM docs WHERE docs MATCH 'alpha'",2,"MATCH");
 expect(db,"SELECT count(*) FROM docs WHERE docs MATCH 'NEAR(alpha beta, 5)'",1,"NEAR");
 expect(db,"SELECT count(*) FROM docs WHERE docs MATCH 'al*'",2,"prefix");
 ranked_rows(db);
 text_contains(db,"SELECT highlight(docs,0,'[',']') FROM docs WHERE docs MATCH 'alpha' AND rowid=1","[alpha]","highlight");
 text_contains(db,"SELECT snippet(docs,0,'[',']','...',8) FROM docs WHERE docs MATCH 'alpha' AND rowid=1","[alpha]","snippet");
 text_contains(db,"SELECT typeof(docs) FROM docs WHERE docs MATCH 'alpha' AND rowid=1","null","typed cursor SQL NULL behavior");
 fts5_api *api=0;sqlite3_stmt *s=0;
 if(sqlite3_prepare_v2(db,"SELECT fts5(?1)",-1,&s,0)!=SQLITE_OK)fail(db,"fts api");
 if(sqlite3_bind_pointer(s,1,&api,"fts5_api_ptr",0)!=SQLITE_OK)fail(db,"api pointer");
 if(sqlite3_step(s)!=SQLITE_ROW)fail(db,"api retrieval");sqlite3_finalize(s);
 if(!api||api->xCreateFunction(api,"fixture_len",0,length_aux,0)!=SQLITE_OK)fail(db,"auxiliary registration");
 expect(db,"SELECT fixture_len(docs) FROM docs WHERE docs MATCH 'alpha' AND rowid=1",16,"custom auxiliary");
 exec(db,"CREATE VIRTUAL TABLE vocabulary USING fts5vocab(docs,'row');");
 expect(db,"SELECT doc FROM vocabulary WHERE term='alpha'",2,"vocabulary internal id");
 exec(db,"BEGIN; INSERT INTO docs(rowid,body) VALUES(4,'alpha epsilon'); UPDATE docs SET body='delta zeta' WHERE rowid=2; DELETE FROM docs WHERE rowid=3; COMMIT;");
 expect(db,"SELECT count(*) FROM docs WHERE docs MATCH 'alpha'",2,"ordinary transactional update/delete");
 if(sqlite3_open(":memory:",&backup)!=SQLITE_OK||sqlite3_open(":memory:",&restored)!=SQLITE_OK)fail(db,"copy handles");
 copy_database(backup,db);copy_database(restored,backup);
 expect(restored,"SELECT count(*) FROM docs",3,"backup and restore row preservation");
 expect(restored,"SELECT count(*) FROM docs WHERE docs MATCH 'alpha'",2,"restored FTS index");
 text_contains(restored,"PRAGMA integrity_check","ok","ordinary integrity check");
 sqlite3_close(restored);sqlite3_close(backup);sqlite3_close(db);
 puts("ORDINARY_FTS_COMPATIBILITY_PASS");return 0;
}
