# Inventory Product API | .NET 10 / ASP.NET Core + EF Core + SQLite

Projek UTS Backend menggunakan DOTNET

## Persyaratan
- .NET SDK 10.x
- Windows PowerShell / terminal
- VS Code + C# Dev Kit atau Visual Studio
- Postman, atau Swagger UI
- (opsional) SQLite Viewer / DBeaver


## 1. Cara Restore
```powershell
dotnet restore
dotnet build
```

## 2. Install EF CLI versi cocok dengan provider
```powershell
dotnet tool install --global dotnet-ef --version 10.0.15
```
Jika tool sudah terpasang, gunakan `dotnet tool update --global dotnet-ef --version 10.0.15`.

## 3. Buat migration dan database
```powershell
dotnet ef migrations add InitialCreate
dotnet ef database update
dotnet ef migrations list
```
Perintah membuat folder `Migrations/`, file `inventory.db`, tabel `Products`, `__EFMigrationsHistory`.

## 4. Jalankan
```powershell
dotnet run --launch-profile http
```
Lalu buka http://localhost:5050/swagger

## 6. Uji
Ikuti `InventoryApi.http` di VS Code (REST Client) atau gunakan `tests/InventoryAPI.postman_collection.json`. Urutan skenario: GET kosong, POST valid, GET ID, PUT, POST invalid, POST duplicate, GET 404, DELETE, DELETE 404.

## Desain
- Controller tidak langsung mengembalikan entity, melainkan ProductResponseDto.
- Input POST/PUT memiliki DTO dan validasi otomatis `ApiController`.
- Code dinormalisasi uppercase; SQLite UNIQUE + NOCASE menjaga integritas.
- Query pembacaan memakai `AsNoTracking`.
- Exception tak terduga ditangkap global, dicatat via ILogger dan dikembalikan dalam bentuk ProblemDetails tanpa stack trace.
- EF Core API memakai async/await dan CancellationToken.
