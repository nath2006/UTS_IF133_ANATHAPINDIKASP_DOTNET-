import angular from 'angular';
import 'angular-route';

type Item = {id: number; code: string; name: string; price: number; stock: number; isActive: boolean};
type ResponseError = {status: number; data?: {detail?: string; errors?: Record<string,string[]>}};
const products = '/api/products';
const rupiah = new Intl.NumberFormat('id-ID', {maximumFractionDigits: 2});

const app = angular.module('inventory', ['ngRoute']);
app.config(['$routeProvider','$locationProvider', ($route: ng.route.IRouteProvider, location: ng.ILocationProvider) => {
  location.html5Mode(true);
  $route.when('/login', {templateUrl:'login.html', controller:'Login', controllerAs:'vm'})
        .when('/barang', {templateUrl:'barang.html', controller:'Barang', controllerAs:'vm'})
        .otherwise({redirectTo:'/barang'});
}]);

// Share the result of login and logout across the two views, never the password.
let message = '';
class Login {
  username = '';
  password = '';
  busy = false;
  error = '';
  notice = message;
  constructor(private http:ng.IHttpService, private location:ng.ILocationService) { message=''; }
  enter() {
    if (this.busy) return;
    this.notice=''; this.error='';
    if (!this.username || !this.password) { this.error='Isi username dan password.'; return; }
    this.busy=true;
    this.http.post('/api/login',{username:this.username,password:this.password}).then(() => {
      message='Login berhasil.';
      this.location.path('/barang').replace();
    }, (e:ResponseError) => {
      this.error=e.status===401?'Username atau password salah.':'Server tidak dapat dihubungi.';
    }).finally(()=>{this.password='';this.busy=false;});
  }
}
app.controller('Login',['$http','$location',Login]);

class Barang {
  rows:Item[]=[];
  visible:Item[]=[];
  item:Partial<Item>={};
  mode:'add'|'edit'|'detail'|'remove'='add';
  query=''; status=''; stockFilter=false; sort=0;
  page=1; size=8; count=0; units=0; out=0; inactive=0;
  busy=false; loading=false; failed=false; inModal=false; error=''; toast='';
  errors:Record<string,string>={};
  timer?:ng.IPromise<void>;
  currency=(v:number)=>'Rp'+rupiah.format(v);
  get dialog(){return document.getElementById('editor') as HTMLDialogElement;}

  constructor(private http:ng.IHttpService,private location:ng.ILocationService,
              private later:ng.ITimeoutService,scope:ng.IScope){
    const welcome=message; message=''; this.load(welcome);
    this.later(()=>{
      this.dialog.oncancel=e=>{ if(this.busy)e.preventDefault(); };
      this.dialog.onclose=()=>scope.$evalAsync(()=>{ this.inModal=false; this.error=''; });
    });
    scope.$on('$destroy',()=>this.later.cancel(this.timer));
  }
  notify(text:string){
    this.later.cancel(this.timer);this.toast=text;
    this.timer=this.later(()=>{this.toast='';},3600);
  }
  fail=(e:ResponseError)=>{
    if(e.status===401){this.location.path('/login').replace();return;}
    if(e.status===409){this.errors.code='Kode barang sudah digunakan.';this.error='Kode sudah terdaftar. Gunakan kode lain.';}
    else if(e.status===400){this.error=Object.values(e.data?.errors??{}).flat()[0]||'Periksa kembali data barang.';}
    else if(e.status===404){this.error='Barang tidak ditemukan. Muat ulang daftar barang.';}
    else this.error='Data tidak dapat diproses. Periksa koneksi dan coba lagi.';
  };
  load(notice=''){
    this.error='';this.loading=true;this.failed=false;
    this.http.get<Item[]>(products).then(r=>{
      this.rows=r.data;
      this.units=this.rows.reduce((n,x)=>n+x.stock,0);
      this.out=this.rows.filter(x=>!x.stock).length;
      this.inactive=this.rows.filter(x=>!x.isActive).length;
      this.filter(this.page);
      if(notice)this.notify(notice);
    },(e:ResponseError)=>{this.failed=true;this.fail(e);}).finally(()=>{this.loading=false;});
  }
  filter(page=1){
    const q=this.query.trim().toLowerCase();
    const matches=this.rows.filter(x=>(!this.status||this.status===String(x.isActive))&&
      (!this.stockFilter||!x.stock)&&[x.code,x.name].some(t=>t.toLowerCase().includes(q)));
    if(this.sort)matches.sort((a,b)=>(a.stock-b.stock)*this.sort);
    this.count=matches.length; this.page=Math.max(1,Math.min(page,Math.ceil(this.count/this.size)));
    this.visible=matches.slice((this.page-1)*this.size,this.page*this.size);
  }
  reset(){this.query=this.status='';this.sort=0;this.stockFilter=false;this.filter();}
  open(mode:Barang['mode'],row?:Item){
    if(this.busy||this.loading)return;
    this.mode=mode;this.error='';this.toast='';this.errors={};
    const display=(item:Partial<Item>)=>{
      this.item={...item};
      // ng-if renders the relevant dialog content in the next digest.
      this.later(()=>{this.inModal=true;this.dialog.showModal();});
    };
    if(!row||mode==='remove'){display(row??{isActive:true});return;}
    this.busy=true;
    this.http.get<Item>(products+'/'+row.id).then(r=>display(r.data),this.fail).finally(()=>{this.busy=false;});
  }
  cancel(){if(!this.busy){this.dialog.close();this.error='';}}
  changed(key:string){
    delete this.errors[key];
    if(!Object.keys(this.errors).length)this.error='';
  }
  validate(){
    const {code,name,price,stock}=this.item;
    this.errors={};
    if(!code?.trim())this.errors.code='Kode barang wajib diisi.';
    else if(code.trim().length>20)this.errors.code='Maksimal 20 karakter.';
    if(!name?.trim())this.errors.name='Nama barang wajib diisi.';
    else if(name.trim().length>100)this.errors.name='Maksimal 100 karakter.';
    if(price==null||price<0.01||price>999999999.99||Number(price.toFixed(2))!==price)
      this.errors.price='Harga 0,01 sampai 999.999.999,99 dengan maksimal 2 desimal.';
    if(stock==null||!Number.isInteger(stock)||stock<0||stock>2147483647)
      this.errors.stock='Stok harus bulat, dari 0 sampai 2.147.483.647.';
    if(Object.keys(this.errors).length){this.error='Periksa kolom yang ditandai.';return false;}
    return true;
  }
  save(){
    if(this.busy||this.mode==='detail')return;
    this.error='';
    const {id,...body}=this.item;
    const remove=this.mode==='remove';
    if(!remove&&!this.validate())return;
    this.busy=true;
    const request=remove?this.http.delete(products+'/'+id):id?this.http.put(products+'/'+id,body):this.http.post(products,body);
    request.then(()=>{
      this.dialog.close();
      if(!id){this.reset();this.page=Math.floor(this.rows.length/this.size)+1;}
      this.load(`${body.name} berhasil ${remove?'dihapus':id?'diperbarui':'ditambahkan'}.`);
    },this.fail).finally(()=>{this.busy=false;});
  }
  exit(){
    if(this.busy)return;
    this.busy=true;
    this.http.post('/api/logout',{}).then(()=>{
      message='Anda sudah keluar.';this.location.path('/login').replace();
    },this.fail).finally(()=>{this.busy=false;});
  }
}
app.controller('Barang',['$http','$location','$timeout','$scope',Barang]);
