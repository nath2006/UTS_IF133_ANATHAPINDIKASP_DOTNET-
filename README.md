# Inventory Barang | Pertemuan 10

**Tugas Laporan milestone project** | IF133 - Pemrograman .NET

Pada pertemuan ke-10 ini saya melanjutkan backend **Inventory Product API** yang saya buat saat UTS ([commit `f915d02`](https://github.com/nath2006/UTS_IF133_ANATHAPINDIKASP_DOTNET-/commit/f915d02dd80975a9941646c54e160af212922492)). Controller, DTO dan validasi barang dari UTS tetap saya gunakan. Untuk milestone ini saya mengganti database dari SQLite ke **MySQL** dan menambahkan login serta frontend di folder **`FE/`**.

Sebelumnya saya mengecek data barang melalui Swagger. Sekarang admin bisa menambah, melihat, mengedit dan menghapus barang langsung dari halaman **Daftar barang**. Admin juga bisa mencari nama atau kode barang, mengurutkan stok dan melihat barang yang stoknya habis.

[Lampiran PDF: cara menjalankan project setelah clone](docs/Lampiran-Pertemuan-10.pdf)

## Pertama kali menjalankan project

Siapkan Git, .NET SDK 10, Node.js 24 dengan npm 11, dan MySQL 8. Contoh berikut menggunakan PowerShell di Windows. Jika menggunakan Laragon, cukup aktifkan MySQL. Aplikasi ini tidak memerlukan Apache atau server frontend terpisah.

### 1. Clone repository

Buka PowerShell di folder tempat project akan disimpan. Jika sudah melakukan clone, buka folder yang berisi `UTS_IF133_1003240007.csproj` dan langsung lanjut ke langkah 2.

```powershell
git clone https://github.com/nath2006/UTS_IF133_ANATHAPINDIKASP_DOTNET-.git Inventory-IF133-P10
cd Inventory-IF133-P10
```

### 2. Cek MySQL

Konfigurasi bawaan untuk praktikum lokal ada di `appsettings.json`:

| Pengaturan | Nilai |
| --- | --- |
| Server dan port | `127.0.0.1:3306` |
| Database | `inventory_if133` |
| User MySQL | `root` |
| Password MySQL | Kosong |

Saat backend dijalankan, EF Core menerapkan migration dari `Migrations/MySQL/`. Jika database belum ada, akun MySQL perlu izin membuat database dan tabel. Tidak perlu mengimpor SQL atau membuat migration baru. Pada instalasi baru daftar barang masih kosong. File `inventory.db` dari UTS tidak digunakan dan isinya tidak dipindahkan otomatis.

Jika pengaturan MySQL berbeda, atur `ConnectionStrings__DefaultConnection` secara lokal sebelum menjalankan backend. Jangan commit password ke GitHub dan jangan gunakan akun `root` tanpa password di server publik.

### 3. Install dan build frontend

Jalankan dari folder utama, bukan dari dalam `FE/`. Opsi `--prefix FE` memberi tahu npm lokasi `package.json` dan `package-lock.json`.

```powershell
npm ci --prefix FE
npm run build --prefix FE
```

Hasil build berupa `index.html`, `app.js`, `style.css` dan font di `wwwroot/`. Folder ini tidak ikut di-clone. ASP.NET Core menyajikan frontend dari folder tersebut, jadi tidak perlu `ng serve`.

### 4. Jalankan backend dan login

Dari terminal yang sama, jalankan:

```powershell
dotnet restore
$pass = Read-Host 'Buat password admin minimal 12 karakter' -AsSecureString
$env:INVENTORY_PASSWORD = [Net.NetworkCredential]::new('', $pass).Password
dotnet run --launch-profile http
```

Tunggu sampai muncul `Now listening on: http://localhost:5126`. Buka [halaman login](http://localhost:5126/login), masukkan username `admin` dan password yang baru dibuat di terminal. Password ini untuk aplikasi, bukan password MySQL.

Untuk mengecek integrasi, klik **Tambah barang**, isi form, simpan dan refresh halaman. Jika barang tetap tampil, buka [Swagger](http://localhost:5126/swagger) di browser yang sama dan cek `GET /api/products`. Sebelum login, endpoint tersebut mengembalikan `401`.

### Menjalankan kembali

- Hentikan server dengan `Ctrl+C`. Jika masih di terminal yang sama, cukup ulangi `dotnet run --launch-profile http`.
- Jika membuka terminal baru, atur kembali `INVENTORY_PASSWORD` seperti pada langkah 4.
- Jika kode frontend berubah, ulangi `npm run build --prefix FE`. Jalankan `npm ci --prefix FE` terlebih dahulu jika dependency berubah.
- Jika halaman login tidak muncul, periksa `wwwroot/index.html` dan hasil build langkah 3. Jika koneksi database gagal, cek MySQL, port dan hak akses user pada langkah 2.

## Struktur project

| Lokasi | Fungsi |
| --- | --- |
| `FE/` | AngularJS 1.8.3, TypeScript dan Tailwind CSS 4. |
| `Program.cs` dan `Controllers/` | Backend ASP.NET Core Web API lanjutan UTS, login dan endpoint barang. |
| `Dtos/`, `Models/`, `Data/` | Validasi, entity Product dan koneksi EF Core ke MySQL. |
| `Migrations/MySQL/` | Migration aktif. Migration lama di tingkat atas `Migrations/` tidak dikompilasi. |
| `test/milestone.py` | Pengujian browser, API dan database terpisah. |

## Endpoint dan validasi

| Method dan endpoint | Fungsi | Status |
| --- | --- | --- |
| `POST /api/login` | Login dengan `username` dan `password` | 204, 401 |
| `GET /api/products` | Mengambil daftar barang | 200, 401 |
| `GET /api/products/{id}` | Mengambil detail barang | 200, 404, 401 |
| `POST /api/products` | Menambahkan barang | 201, 400, 409, 401 |
| `PUT /api/products/{id}` | Mengubah barang | 204, 400, 404, 409, 401 |
| `DELETE /api/products/{id}` | Menghapus barang | 204, 404, 401 |
| `POST /api/logout` | Menghapus cookie login | 204, 401 |

Contoh request body untuk tambah dan edit:

```json
{"code":"MS-01","name":"Mouse Wireless","price":85000,"stock":10,"isActive":true}
```

Kode dan nama wajib diisi, maksimal 20 dan 100 karakter. Kode tidak boleh sama. Harga minimal 0,01 dengan maksimal dua angka desimal. Contohnya, `12.34` diterima, sedangkan `12.345` ditolak agar harga tidak berubah saat disimpan di MySQL. Stok berupa bilangan bulat yang tidak negatif. Contoh request lain tersedia di `InventoryApi.http`.

## Pengujian dan batasan

Setelah build Debug, jalankan `uv run --with playwright python test/milestone.py` dari folder utama jika ingin mengulang pengujian. Diperlukan Chrome, uv, MySQL CLI di PATH dan port 5137 yang kosong. Tes membuat database sementara `inventory_if133_review_...` dan menghapus hanya database uji tersebut setelah selesai. Hasil pengujian tersimpan di `test/results/`.

Project ini untuk praktikum lokal. AngularJS 1.x sudah tidak mendapat dukungan resmi. Saat ini baru ada satu akun admin. Pengembangan selanjutnya mencakup riwayat barang masuk dan keluar, hak akses petugas, serta pagination di backend.