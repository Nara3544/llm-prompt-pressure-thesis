"""Unexecuted normal notebook with one dedicated literal ACK input path."""
import json


def notebook(archive_name,archive_sha,plan):
    cells=[]
    def md(s): cells.append({'cell_type':'markdown','metadata':{},'source':s.splitlines(True)})
    def code(s): cells.append({'cell_type':'code','metadata':{},'source':s.splitlines(True),'execution_count':None,'outputs':[]})
    md('# LFM Colab・120入力の技術校正（未登録候補）\n\nSETUP-0047のソフトウェア準備です。別EXP登録・source固定・独立受理・bind前は動きません。chunk=5は候補で、wall上限とともに未来のEXPで固定します。旧2入力・Windows69回答を補完しません。生成コードの実行・採点はありません。\n')
    md('## 固定パラメーター\n\n登録済みZIPをFiles Uploadで `/content/` へ置きます。全セルは初期無効。同じVMで順に進め、失敗後は継続しません。Parametersの再実行はしないでください。\n')
    code("""from pathlib import Path, PurePosixPath
import base64, hashlib, json, os, subprocess, sys, threading, time, zipfile
sys.dont_write_bytecode = True
EXPERIMENT_ID = EXP_VALUE
ATTEMPT = 'REPLACE_WITH_FRESH_UNIQUE_ATTEMPT'
RUNTIME_ROOT = Path('/content/lfm_colab_pilot')
STATE_ROOT = Path('/content/lfm_colab_pilot_state')
LAUNCH_ZIP_NAME = ZIP_VALUE
LAUNCH_ZIP_SHA256 = SHA_VALUE
POLICY = POLICY_VALUE
BOOTSTRAPPED = False
ACK_TIMER = None
AUDIT_WRITE_FAILURES = []

def file_sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def notebook_event(name,value):
    side=STATE_ROOT/EXPERIMENT_ID/'launches'/ATTEMPT
    if not side.is_dir():
        raise FileNotFoundError('Notebook audit sidecar unavailable: '+str(side))
    target=side/(name+'_'+str(time.time_ns())+'.json')
    with target.open('x',encoding='utf-8') as stream:
        stream.write(json.dumps({'at_epoch':time.time(),**value},sort_keys=True)+'\\n')
        stream.flush(); os.fsync(stream.fileno())

def notebook_notice(message):
    # Independent of sidecar storage; neither stream can block shutdown on I/O.
    for stream in (sys.stderr,sys.stdout):
        try:
            print(message,file=stream,flush=True)
            return
        except Exception:
            pass

def best_effort_notebook_event(name,value):
    try:
        notebook_event(name,value)
        return True
    except Exception as error:
        record={'event':name,'error':repr(error),'durable_audit_confirmed':False}
        AUDIT_WRITE_FAILURES.append(record)  # memory only, never called durable
        notebook_notice('AUDIT EVENT NOT SAVED (memory only): '+json.dumps(record,ensure_ascii=False))
        return False

def request_shutdown(reason):
    try:
        best_effort_notebook_event('shutdown_request',{'reason':reason,'actual_session_shutdown_verified':False})
        notebook_notice('Runtime 終了要求: '+reason+'。統括はsession一覧で実停止を別に確認してください。')
    finally:
        # Even audit/console failure must not prevent attempting unassign.
        try:
            from google.colab import runtime
            runtime.unassign()
        except Exception as error:
            best_effort_notebook_event('shutdown_request_error',{'error':repr(error)})
            notebook_notice('終了要求未確認: '+repr(error))

def call_stage(action,index=None,ack_raw=None,ack_sha=None):
    assert BOOTSTRAPPED and EXPERIMENT_ID != 'UNREGISTERED','登録済みZIP検証が必要'
    command=[sys.executable,'-B',str(RUNTIME_ROOT/'tools/lfm_colab_pilot_v1/controller.py'),action,
             '--root',str(RUNTIME_ROOT),'--experiment-id',EXPERIMENT_ID,'--attempt',ATTEMPT]
    if index is not None: command+=['--chunk',str(index)]
    if action=='preflight': command+=['--launch',str(Path('/content')/LAUNCH_ZIP_NAME),'--launch-sha256',LAUNCH_ZIP_SHA256]
    if ack_raw is not None: command+=['--ack-base64',base64.b64encode(ack_raw).decode('ascii'),'--ack-sha256',ack_sha]
    ceiling={'preflight':90,'environment':1050,'acquire':960,'live':360,'generate':(POLICY['chunk_wall_seconds'] or 0)+120}.get(action,240)
    return subprocess.run(command,check=True,timeout=ceiling)

def arm_checkpoint_wait(label):
    global ACK_TIMER
    receipt_path=STATE_ROOT/EXPERIMENT_ID/'launches'/ATTEMPT/(label+'_checkpoint_receipt.json')
    receipt=json.loads(receipt_path.read_text(encoding='utf-8'))
    remaining=receipt['ack_deadline_epoch']-time.time()
    def expire():
        try:
            best_effort_notebook_event('ack_timeout',{'phase':label,'ack_deadline_epoch':receipt['ack_deadline_epoch'],'transfer_may_be_incomplete':True})
        finally:
            request_shutdown('PC検証ACKが600秒内に完了しなかった')
    if remaining<=0:
        expire()
        raise TimeoutError('転送前を含めACK期限超過')
    if ACK_TIMER is not None: ACK_TIMER.cancel()
    ACK_TIMER=threading.Timer(remaining,expire); ACK_TIMER.daemon=True; ACK_TIMER.start()
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
    print('Files DownloadでこのZIPをPCへ保存し、独立保持launch ZIPとPC verifierで照合。専用ACKセルへPCの同じJSON bytesを貼付。')

def checkpoint_wait(label):
    try:
        return arm_checkpoint_wait(label)
    except BaseException:
        request_shutdown('回収待機の記録または期限管理に失敗。後続生成禁止')
        raise

def run_stage(action,index=None,ack_raw=None,ack_sha=None):
    try:
        return call_stage(action,index,ack_raw,ack_sha)
    except BaseException:
        audit_saved=best_effort_notebook_event('notebook_action_failure',{'action':action,'chunk':index})
        try:
            call_stage('checkpoint_failure')
            checkpoint_wait('failure')
            notebook_notice('失敗ZIPだけ回収。後続生成は禁止。600秒以内に終了要求し、実session停止を統括が確認。')
        except BaseException as capture_error:
            notebook_notice('安全な失敗ZIP未確認: '+repr(capture_error))
            request_shutdown(action+'失敗・安全な回収状態未確認')
        finally:
            if not audit_saved:
                request_shutdown(action+'失敗・監査イベント未保存。後続生成禁止')
        raise
""".replace('EXP_VALUE',repr(plan['experiment_id'] or 'UNREGISTERED')).replace('ZIP_VALUE',repr(archive_name)).replace('SHA_VALUE',repr(archive_sha)).replace('POLICY_VALUE',repr(plan['policy'])))
    md('## 起動ZIPの検証と展開\n\nモデル・環境操作より先に、SHAと全memberを検証します。UNREGISTEREDは展開前に拒否します。\n')
    code("""DO_BOOTSTRAP = False
if DO_BOOTSTRAP:
    DO_BOOTSTRAP = False
    try:
        assert EXPERIMENT_ID!='UNREGISTERED' and not ATTEMPT.startswith('REPLACE')
        launch=Path('/content')/LAUNCH_ZIP_NAME
        assert file_sha(launch)==LAUNCH_ZIP_SHA256 and not RUNTIME_ROOT.exists()
        with zipfile.ZipFile(launch) as z:
            names=z.namelist(); manifest=json.loads(z.read('bundle_manifest.json'))
            assert len(names)==len(set(names)) and sum(i.file_size for i in z.infolist())<=64*1024**2
            assert set(names)==set(manifest['members'])|{'bundle_manifest.json'}
            registered=json.loads(z.read('registered_plan.json'))
            assert registered['execution_enabled'] is True and registered['experiment_id']==EXPERIMENT_ID
            assert registered['policy']==POLICY and registered['protocol_id']=='lfm_colab_pilot_v1'
            for name in names:
                part=PurePosixPath(name); info=z.getinfo(name); raw=z.read(name)
                assert not part.is_absolute() and '\\\\' not in name and ':' not in name and all(p not in ('','.','..') for p in name.split('/'))
                assert not info.is_dir() and (info.external_attr>>16)&0o170000 in (0,0o100000)
                if name!='bundle_manifest.json':
                    assert len(raw)==manifest['members'][name]['bytes'] and hashlib.sha256(raw).hexdigest()==manifest['members'][name]['sha256']
            RUNTIME_ROOT.mkdir()
            for name in names:
                p=RUNTIME_ROOT/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(name))
        BOOTSTRAPPED=True
        print('全member検証。モデル未読込。')
    except BaseException:
        request_shutdown('Bootstrap失敗')
        raise
else:
    print('Bootstrap disabled')
""")
    for action,text in [('preflight','固定Python/pip、A100/L4、空きdisk、競合processを確認。'),('environment','Linux55の固定lock環境を復元・完全一致確認。依存更新・dtype変更なし。'),('acquire','公開固定12filesをhash検証。Drive認証なし。')]:
        md('## '+action+'\n\n'+text+'\n')
        code(f"DO_{action.upper()} = False\nif DO_{action.upper()}:\n    DO_{action.upper()} = False\n    run_stage('{action}')\nelse:\n    print('{action} disabled')\n")
    md('## 次の1chunkだけ生成して累積ZIPを作成\n\n初回または直前ACK受理後に1回実行。毎回livegate→生成→保存物検証→checkpointの順です。chunk区切り・wall上限は登録後のPOLICYに固定。全EOS・コード取得を完走条件にしません。\n')
    code("""DO_NEXT_CHUNK = False
if DO_NEXT_CHUNK:
    DO_NEXT_CHUNK = False
    assert BOOTSTRAPPED and POLICY['chunk_size'] is not None
    side=STATE_ROOT/EXPERIMENT_ID/'launches'/ATTEMPT
    index=1
    while (side/('chunk_'+str(index).zfill(3)+'_ack_verified.json')).exists(): index+=1
    run_stage('live',index)
    run_stage('generate',index)
    run_stage('checkpoint',index)
    checkpoint_wait('chunk_'+str(index).zfill(3))
else:
    print('Next chunk disabled')
""")
    md('## PC検証済みのACK JSONを専用入力へ貼付\n\nPC verifierが実ZIPを検証して作ったACKファイルの1行JSONとSHA256を、実行後に現れる2つの入力欄へ貼付します。Pythonソース欄へ貼らず、JSONを編集しません。元ファイル末尾の改行1byteはセルで復元し、同一bytesのSHAを照合します。FilesでACKをアップロードする経路はありません。Notebook表示やcheckboxだけでは回収済みになりません。期限600秒は転送待ちも含みます。\n')
    code("""DO_ACCEPT_PC_ACK = False
if DO_ACCEPT_PC_ACK:
    DO_ACCEPT_PC_ACK = False
    assert BOOTSTRAPPED and EXPERIMENT_ID!='UNREGISTERED'
    side=STATE_ROOT/EXPERIMENT_ID/'launches'/ATTEMPT
    index=1
    while (side/('chunk_'+str(index).zfill(3)+'_ack_verified.json')).exists(): index+=1
    # input() values are data only: never eval/exec, shell interpolation, or code edits.
    ack_line=input('PC verifier ACK JSON (one line, unchanged): ')
    ack_sha=input('PC ACK_SHA256 (64 hex): ')
    raw=(ack_line+'\\n').encode('utf-8')
    run_stage('ack',index,raw,ack_sha)
    if ACK_TIMER is not None: ACK_TIMER.cancel()
    if min(index*POLICY['chunk_size'],120)==120:
        try:
            best_effort_notebook_event('final_pc_ack_accepted',{'completed_rows':120,'actual_session_shutdown_verified':False})
        finally:
            request_shutdown('最終PC ACK受理。統括が実session0を別に確認')
    else:
        print('PC ACK受理。同VMで次の1chunkセルへ。')
else:
    print('ACK disabled')
""")
    md('## 終了と別途の実session確認\n\n失敗・期限・完了時は終了要求を行い、統括がColab session管理画面で実session0を確認して正本へ記録します。タイマーの終了要求だけでは停止の証明になりません。回収前のVM喪失は未回収として残し、跨VM復旧はしません。\n')
    code("""DO_SHUTDOWN = False
if DO_SHUTDOWN:
    DO_SHUTDOWN = False
    if ACK_TIMER is not None: ACK_TIMER.cancel()
    request_shutdown('手動終了要求・実session停止確認は統括担当')
else:
    print('Shutdown disabled')
""")
    return {'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'},
            'accelerator':'GPU','colab':{'gpuType':'A100'},'execution_enabled':plan['execution_enabled'],'protocol_id':'lfm_colab_pilot_v1'},'cells':cells}
