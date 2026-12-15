using InventoryApi.Models;
using Microsoft.EntityFrameworkCore;

namespace InventoryApi.Data;

public sealed class InventoryDbContext(DbContextOptions<InventoryDbContext> options)
    : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Product>(entity =>
        {
            entity.ToTable("Products", table =>
                table.HasCheckConstraint("CK_Products_Stock_NonNegative", "`Stock` >= 0"));

            entity.HasKey(product => product.Id);
            entity.Property(product => product.Code)
                .IsRequired()
                .HasMaxLength(20)
                .UseCollation("utf8mb4_0900_as_ci");
            entity.HasIndex(product => product.Code).IsUnique();

            entity.Property(product => product.Name)
                .IsRequired()
                .HasMaxLength(100);

            entity.Property(product => product.Price).HasPrecision(18, 2);
        });
    }
}
