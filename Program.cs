using InventoryApi.Data;
using InventoryApi.Middleware;
using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.Authentication;
using System.Security.Claims;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddAuthentication("Inventory").AddCookie("Inventory", options =>
{
    options.Cookie.Name = "Inventory.IF133";
    options.Cookie.HttpOnly = true;
    options.Cookie.SameSite = SameSiteMode.Strict;
    options.ExpireTimeSpan = TimeSpan.FromMinutes(30);
    options.Events.OnRedirectToLogin = context =>
    {
        context.Response.StatusCode = StatusCodes.Status401Unauthorized;
        return Task.CompletedTask;
    };
});
builder.Services.AddAuthorization();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var connectionString = builder.Configuration.GetConnectionString("DefaultConnection")
    ?? throw new InvalidOperationException("Connection string 'DefaultConnection' belum diatur.");

builder.Services.AddDbContext<InventoryDbContext>(options =>
    options.UseMySQL(connectionString));

builder.Services.AddExceptionHandler<GlobalExceptionHandler>();
builder.Services.AddProblemDetails(options =>
{
    options.CustomizeProblemDetails = context =>
        context.ProblemDetails.Extensions["traceId"] = context.HttpContext.TraceIdentifier;
});

var app = builder.Build();

// Menangani exception secara konsisten tanpa mengirim stack trace ke client.
app.UseExceptionHandler();

// Dokumentasi API hanya tersedia di lingkungan Development.
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

var password = Environment.GetEnvironmentVariable("INVENTORY_PASSWORD");
if (string.IsNullOrWhiteSpace(password) || password.Length < 12)
    throw new InvalidOperationException("Atur INVENTORY_PASSWORD minimal 12 karakter.");

using (var scope = app.Services.CreateScope())
    await scope.ServiceProvider.GetRequiredService<InventoryDbContext>().Database.MigrateAsync();

app.UseDefaultFiles();
app.UseStaticFiles();
app.UseAuthentication();
app.UseAuthorization();

app.MapPost("/api/login", async (LoginInput input, HttpContext context) =>
{
    if (input.Username != "admin" || input.Password != password)
        return Results.Unauthorized();
    var identity = new ClaimsIdentity([new Claim(ClaimTypes.Name, input.Username)], "Inventory");
    await context.SignInAsync("Inventory", new ClaimsPrincipal(identity));
    return Results.NoContent();
}).Produces(204).Produces(401);

app.MapPost("/api/logout", async (HttpContext context) =>
{
    await context.SignOutAsync("Inventory");
    return Results.NoContent();
}).RequireAuthorization().Produces(204).Produces(401);

app.MapControllers().RequireAuthorization();
app.MapFallbackToFile("/login", "index.html");
app.MapFallbackToFile("/barang", "index.html");
app.Run();

record LoginInput(string Username, string Password);
