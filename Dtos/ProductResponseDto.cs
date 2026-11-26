namespace InventoryApi.Dtos;

public sealed record ProductResponseDto(
    int Id,
    string Code,
    string Name,
    decimal Price,
    int Stock,
    bool IsActive);
