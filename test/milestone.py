"""Exercise the real AngularJS app and API against an isolated MySQL schema."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from urllib.request import urlopen
import json, os, secrets, socket, subprocess, time

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT=Path(os.getenv('IF133_EVIDENCE', ROOT/'test'/'results')).resolve()
OUT.mkdir(exist_ok=True,parents=True)
BASE='http://127.0.0.1:5137'
PRODUCTS=BASE+'/api/products'
DB='inventory_if133_review_'+secrets.token_hex(6)
PASSWORD=secrets.token_urlsafe(24)

def sql(query,table=False):
    return subprocess.check_output(['mysql','--no-defaults','-h127.0.0.1','-uroot',*(['--table','-vvv',DB] if table else ['-BN']),'-e',query],text=True).strip()

def db_check(stage,expected):
    query="SELECT Id, Code, Name, Price, Stock, IsActive FROM Products WHERE Code='MS-01'"
    assert sql(f"SELECT Stock FROM `{DB}`.Products WHERE Code='MS-01'")==expected
    (OUT/(stage+'.txt')).write_text(sql(query,True))

def exercise(b):
    context=b.new_context(viewport={'width':1240,'height':850},device_scale_factor=1.4)
    context.set_default_timeout(35000)
    p=context.new_page();api=context.request
    failures=[];network=[];tests=[]
    p.on('pageerror',lambda err:failures.append(str(err)))
    p.on('console', lambda m:failures.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text and 'status of 401' not in m.text else None)
    def listen(r):
        if r.url.startswith(BASE+'/api/'):
            network.append(f'{r.request.method:7} {r.url.removeprefix(BASE):26} {r.status}')
    p.on('response',listen)
    def shot(name,loc=None):
        p.mouse.move(0,0);p.wait_for_timeout(230)
        if loc is not None:loc.screenshot(path=OUT/(name+'.png'),animations='disabled')
        else:p.screenshot(path=OUT/(name+'.png'),animations='disabled',full_page=True)
    def button(name,scope=p):return scope.get_by_role('button',name=name,exact=True)
    def click(name,verb,status,scope=p):
        with p.expect_response(lambda r:r.request.method==verb and '/api/' in r.url) as rr:button(name,scope).click()
        r=rr.value;assert r.status==status,(r.url,r.status,status);return r
    def call(verb,route,status,desc,data=None):
        r=api.fetch(BASE+route,method=verb,data=data)
        tests.append(f'{verb:7} {route:23} {r.status}   {desc}')
        assert r.status==status,(route,r.status,status)
        return r.json() if r.body() else None
    def fill(**kw):
        for k,v in kw.items():p.locator('[name='+k+']').fill(str(v))
    dlg=p.locator('dialog[open]');row=p.locator('tbody tr').filter(has_text='MS-01')
    def show(text):expect(p.get_by_text(text,exact=True).first).to_be_visible()
    def wait_done():expect(dlg).to_have_count(0);expect(p.locator('[aria-busy=true]')).to_have_count(0)
    def swagger(name,status):
        q=context.new_page();q.goto(BASE+'/swagger/index.html');q.locator('.opblock').first.wait_for()
        if status==200:shot('swagger',q.locator('.swagger-ui .wrapper').filter(has=q.locator('.opblock')).last)
        q.locator('.opblock-get').filter(has_text='{id}').first.locator('.opblock-summary-control').click()
        box=q.locator('.opblock-get.is-open').first;box.locator('.try-out__btn').click();box.locator('input').first.fill('2')
        with q.expect_response(lambda r:r.url==PRODUCTS+'/2') as res:box.locator('button.execute').click()
        assert res.value.status==status
        box.locator('.live-responses-table .response-col_status').first.wait_for();shot(name,box.locator('.live-responses-table'));q.close()
    assert api.get(BASE+'/barang').status==200,'AngularJS must handle /barang'
    p.goto(BASE+'/barang')
    p.wait_for_url('**/login');p.locator('[name=username]').wait_for();shot('login')
    assert p.evaluate('angular.version.full')=='1.8.3'
    with open(OUT/'env.txt','w') as fp:print('AngularJS',p.evaluate('angular.version.full'),'Chrome',b.version,file=fp)
    fill(username='admin',password='wrong');click('Masuk','POST',401);show('Username atau password salah.');shot('wrong')
    fill(password=PASSWORD);click('Masuk','POST',204);show('Belum ada barang');shot('empty')
    assert any(c['httpOnly'] and c['sameSite']=='Strict' for c in context.cookies())
    initial={'code':'KB-01','name':'Keyboard USB','price':125000.34,'stock':5,'isActive':True}
    call('POST','/api/products',201,'data awal',initial);p.reload();show('KB-01')
    button('Tambah barang').click();fill(code='  ',name=' ',price=0,stock=-1)
    before=len(network);button('Simpan').click();expect(dlg.locator('[aria-invalid=true]')).to_have_count(4);shot('frontend-invalid',dlg);assert len(network)==before
    fill(code='ms-01',name='Mouse Wireless',price=85000,stock=10);expect(dlg.locator('[aria-invalid=true]')).to_have_count(0);expect(dlg.get_by_role('alert')).to_have_count(0);shot('create',dlg)
    r=click('Simpan','POST',201);created=r.json();assert created['code']=='MS-01' and created['id']==2
    (OUT/'post.json').write_text(json.dumps({'request':r.request.post_data_json,'status':r.status,'response':created},indent=2))
    wait_done();show('MS-01');shot('created');db_check('sql-create','10')
    click('Detail','GET',200,row);shot('detail',dlg);button('Tutup',dlg).click();swagger('read',200)
    button('Tambah barang').click();fill(code='mS-01',name='Mouse Cadangan',price=100000,stock=3);click('Simpan','POST',409);shot('duplicate',dlg);button('Batal').click()
    route='/api/products';detail=route+'/2'
    for verb,path in [('POST',route),('PUT',detail)]:
        for desc,changes in [('kode dan nama kosong',dict(code=' ',name='')),('kode 21 karakter',dict(code='X'*21)),('nama 101 karakter',dict(name='x'*101)),('harga nol, stok negatif',dict(price=0,stock=-1)),('harga melebihi batas',dict(price=1000000000)),('harga tiga desimal',dict(price=12.345)),('stok pecahan',dict(stock=1.5))]:
            invalid=call(verb,path,400,desc,dict(initial,code='QA')|changes)
            if desc.startswith('harga nol'):(OUT/(verb+'-invalid.json')).write_text(json.dumps(invalid,indent=2))
    items=call('GET',route,200,'sesudah validasi')
    assert len(items)==2 and items[0]['price']==initial['price']
    click('Edit','GET',200,row);fill(code='KB-01');click('Simpan perubahan','PUT',409);shot('edit-conflict',dlg)
    fill(code='MS-01',stock=7);expect(dlg.get_by_role('alert')).to_have_count(0);shot('edit',dlg);click('Simpan perubahan','PUT',204);wait_done();shot('saved');p.reload();expect(row.get_by_text('7',exact=True)).to_be_visible();shot('reload');db_check('sql-edit','7')
    for code,name,price,stock,active in [('HD-03','Kabel HDMI 2 m',55000,0,True),('USB-04','Flashdisk 64 GB',110000,2,True),('AU-05','Headset USB',235000,12,False),('LAN-06','Kabel LAN 5 m',48000,6,True)]:
        call('POST',route,201,'data filter',dict(code=code,name=name,price=price,stock=stock,isActive=active))
    p.reload();show('AU-05');shot('dashboard');button('Stok habis').first.click();expect(p.locator('tbody tr')).to_have_count(1);shot('stock');button('Reset filter').click()
    p.get_by_label('Status barang',exact=True).select_option('false');expect(p.locator('tbody tr')).to_have_count(1);shot('inactive');button('Reset filter').click()
    search=p.get_by_placeholder('Cari nama atau kode');search.fill('mouse');expect(p.locator('tbody tr')).to_have_count(1);shot('search');search.fill('tidak-ada');show('Barang tidak ditemukan');button('Reset filter').click()
    button('Stok').click();expect(p.locator('tbody tr').first).to_contain_text('HD-03')
    p.set_viewport_size({'width':390,'height':844});p.wait_for_timeout(200);p.screenshot(path=OUT/'mobile.png');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    click('Edit','GET',200,row);expect(dlg).to_be_visible();p.wait_for_timeout(300)
    p.screenshot(path=OUT/'mobile-edit.png',animations='disabled');button('Batal').click();p.set_viewport_size({'width':1240,'height':850})
    button('Hapus',row).click();shot('confirm',dlg);button('Batal').click();db_check('sql-cancel','7')
    button('Hapus',row).click();click('Ya, hapus','DELETE',204);wait_done();expect(row).to_have_count(0);shot('deleted');db_check('sql-delete','')
    for verb in ('GET','PUT','DELETE'):
        missing=call(verb,detail,404,'id yang sudah dihapus',initial if verb=='PUT' else None)
        assert missing['status']==404
    swagger('notfound',404)
    for i in range(4):call('POST',route,201,'data pagination',dict(initial,code='QA-'+str(i),name='Adaptor '+str(i)))
    p.reload();button('Berikutnya').click();expect(p.locator('tbody tr')).to_have_count(1);shot('page2');button('Sebelumnya').click();expect(p.locator('tbody tr')).to_have_count(8)
    click('Keluar','POST',204);p.wait_for_url('**/login');shot('logout');swagger('unauthorized',401)
    for verb,path in [('GET',route),('GET',detail),('POST',route),('PUT',detail),('DELETE',detail),('POST','/api/logout')]:call(verb,path,401,'tanpa login',initial if verb in ('POST','PUT') else None)
    assert not failures,failures
    for name,lines in [('browser',network),('api',tests)]:
        (OUT/(name+'.txt')).write_text('\n'.join(lines));print(name,len(lines),flush=True)
    context.close()

with socket.socket() as sock:sock.bind(('127.0.0.1',5137))
sql(f'CREATE DATABASE `{DB}` CHARACTER SET utf8mb4')
try:
    with open(OUT/'server.log','w') as log:
        env=dict(os.environ,ASPNETCORE_ENVIRONMENT='Development',INVENTORY_PASSWORD=PASSWORD,ConnectionStrings__DefaultConnection=f'Server=127.0.0.1;User ID=root;Password=;Database={DB}')
        proc=subprocess.Popen(['dotnet','bin/Debug/net10.0/UTS_IF133_1003240007.dll','--urls',BASE],env=env,stdout=log,stderr=log)
        try:
            for _ in range(150):
                if proc.poll() is not None:raise RuntimeError('Lihat server.log')
                try:urlopen(BASE+'/swagger/index.html',timeout=2).close();break
                except OSError:time.sleep(.25)
            with sync_playwright() as runner:
                browser=runner.chromium.launch(channel='chrome');exercise(browser);browser.close()
        finally:proc.terminate();proc.wait()
finally:
    assert DB.startswith('inventory_if133_review_') and len(DB)==len('inventory_if133_review_')+12
    sql(f'DROP DATABASE `{DB}`')