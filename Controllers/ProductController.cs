using InventoryApi.Data;
using InventoryApi.Dtos;
using InventoryApi.Models;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;

namespace InventoryApi.Controllers;

[ApiController]
[Route("api/products")]
public sealed class ProductsController(InventoryDbContext db) : ControllerBase
{
    // GET /api/products
    [HttpGet]
    [ProducesResponseType(typeof(List<ProductResponseDto>), StatusCodes.Status200OK)]
    public async Task<ActionResult<List<ProductResponseDto>>> GetAll(CancellationToken ct)
    {
        var products = await db.Products.AsNoTracking()
            .OrderBy(p => p.Id)
            .Select(p => new ProductResponseDto(
                p.Id, p.Code, p.Name, p.Price, p.Stock, p.IsActive))
            .ToListAsync(ct);

        return Ok(products);
    }

    // GET /api/products/{id}
    [HttpGet("{id:int}")]
    [ProducesResponseType(typeof(ProductResponseDto), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<ProductResponseDto>> GetById(int id, CancellationToken ct)
    {
        var product = await db.Products.AsNoTracking()
            .FirstOrDefaultAsync(p => p.Id == id, ct);

        if (product is null)
            return ProductNotFound(id);

        return Ok(ToResponse(product));
    }

    // POST /api/products
    [HttpPost]
    [ProducesResponseType(typeof(ProductResponseDto), StatusCodes.Status201Created)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status409Conflict)]
    public async Task<ActionResult<ProductResponseDto>> Create(
        [FromBody] CreateProductDto dto, CancellationToken ct)
    {
        var code = NormalizeCode(dto.Code);

        if (await db.Products.AnyAsync(p => p.Code == code, ct))
            return DuplicateCode(code);

        var product = new Product
        {
            Code = code,
            Name = dto.Name.Trim(),
            Price = dto.Price,
            Stock = dto.Stock,
            IsActive = dto.IsActive
        };

        db.Products.Add(product);

        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException ex) when (IsUniqueConstraintViolation(ex))
        {
            return DuplicateCode(code);
        }

        return CreatedAtAction(nameof(GetById),
            new { id = product.Id }, ToResponse(product));
    }

    // PUT /api/products/{id}
    [HttpPut("{id:int}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    [ProducesResponseType(StatusCodes.Status409Conflict)]
    public async Task<IActionResult> Update(
        int id, [FromBody] UpdateProductDto dto, CancellationToken ct)
    {
        var product = await db.Products.FirstOrDefaultAsync(p => p.Id == id, ct);

        if (product is null)
            return ProductNotFound(id);

        var code = NormalizeCode(dto.Code);

        if (await db.Products.AnyAsync(p => p.Code == code && p.Id != id, ct))
            return DuplicateCode(code);

        product.Code = code;
        product.Name = dto.Name.Trim();
        product.Price = dto.Price;
        product.Stock = dto.Stock;
        product.IsActive = dto.IsActive;

        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException ex) when (IsUniqueConstraintViolation(ex))
        {
            return DuplicateCode(code);
        }

        return NoContent();
    }

    // DELETE /api/products/{id}
    [HttpDelete("{id:int}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Delete(int id, CancellationToken ct)
    {
        var product = await db.Products.FirstOrDefaultAsync(p => p.Id == id, ct);

        if (product is null)
            return ProductNotFound(id);

        db.Products.Remove(product);
        await db.SaveChangesAsync(ct);
        return NoContent();
    }

    private ObjectResult ProductNotFound(int id) => Problem(
        statusCode: StatusCodes.Status404NotFound,
        title: "Produk tidak ditemukan",
        detail: $"Produk dengan ID {id} tidak ditemukan.");

    private ObjectResult DuplicateCode(string code) => Problem(
        statusCode: StatusCodes.Status409Conflict,
        title: "Kode produk duplikat",
        detail: $"Kode produk {code} sudah digunakan.");

    private static ProductResponseDto ToResponse(Product p) =>
        new(p.Id, p.Code, p.Name, p.Price, p.Stock, p.IsActive);

    private static string NormalizeCode(string code) => code.Trim().ToUpperInvariant();

    private static bool IsUniqueConstraintViolation(DbUpdateException exception) =>
        exception.InnerException is SqliteException sqliteException &&
        sqliteException.SqliteExtendedErrorCode == 2067;
}
