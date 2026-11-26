using Microsoft.AspNetCore.Diagnostics;

namespace InventoryApi.Middleware;

public sealed class GlobalExceptionHandler(ILogger<GlobalExceptionHandler> logger)
    : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(
        HttpContext httpContext,
        Exception exception,
        CancellationToken cancellationToken)
    {
        logger.LogError(exception,
            "Unhandled error: {Method} {Path}; TraceId={TraceId}",
            httpContext.Request.Method,
            httpContext.Request.Path,
            httpContext.TraceIdentifier);

        httpContext.Response.StatusCode = StatusCodes.Status500InternalServerError;

        await Results.Problem(
            statusCode: StatusCodes.Status500InternalServerError,
            title: "Terjadi kesalahan internal",
            detail: "Server mengalami masalah. Silakan coba lagi nanti."
        ).ExecuteAsync(httpContext);

        return true;
    }
}
