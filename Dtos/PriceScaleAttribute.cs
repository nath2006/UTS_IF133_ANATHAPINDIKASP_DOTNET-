using System.ComponentModel.DataAnnotations;

namespace InventoryApi.Dtos;

public sealed class PriceScaleAttribute() : ValidationAttribute("Price maksimal 2 angka desimal.")
{
    public override bool IsValid(object? value) => value is decimal price && price % 0.01m == 0;
}