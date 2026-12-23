# Writing a backend feature, layer by layer

How one feature is written through Common -> Data -> Application -> Presentation, in the shape of the team's
reference monolith, with the rules of `.claude/rules/backend/architecture.md`, `coding-standards.md`, `testing.md`.
Example feature: `Product` (list, detail, create, update, delete, approve/reject). In an existing repository, open two
real features first; where they differ from this file, follow the repository. Section 7 lists every place where this
file deliberately differs from the reference code.

Order of work: **1 Common -> 2 Data -> 3 Application -> 4 Presentation -> 5 Tests.**

## 0. Building blocks (already in the solution, reused by every feature)
- **Common**
  - `GlobalConstants.PageConfig` (`Start = 1`, `Length = 10`, `MaxLength = 100`), `ConfigKeys`.
  - `PermissionConstants`: one struct per feature, plus `All`, which registers one policy per permission
    (`RequireClaim(RolePolicyConstants.ClaimType, permission)`).
  - `RolePolicyConstants.<Role>.AllowedPermissions`: seeded into the role-claims table by `RoleClaimConfiguration`.
  - Error codes: `Messages/<Feature>ControllerMS` with one nested class per action, and an `Exception` code in each.
  - Helpers:
    - `QueryHelper.ApplySorting` throws `InvalidFilterCriteriaException` for an unknown column.
    - `DateTimeHelper.GetDtOffset()` returns UTC.
    - `CommonHelper`: `TrimData()` (trims every string property and returns the object), plus the claim helpers
      `GetUserId()`, `GetUserIdNullable()` and `GetUserRoleClaims()`.
- **DataAccess**
  - `BaseEntity` (`CreatedBy`, `CreatedAt`, `UpdatedBy`, `UpdatedAt`; `long` and `DateTimeOffset`) and
    `IIsDeletedEntity`.
  - One `IEntityTypeConfiguration<T>` per entity, registered by hand in `MyDbContext.OnModelCreating`.
  - Nullable is off in this project.
- **Repositories**
  - `IUnitOfWork`: `GetRepository<T>()`, `Task<int> SaveChanges()`, `DbContext`.
  - `IBaseRepository<T>` reads:
    - `QueryAll(disableTracking = true)` and `QueryCondition(expr)` both return `Task<IQueryable<T>>`.
    - `Any(expr)`, `FindById(long)` (tracked), `Single(...)`, `Select(...)`, `QueryRaw(sql, params)`.
  - `IBaseRepository<T>` writes: `Add`, `Update`, `Delete` (single, array or list). None take a `CancellationToken`.
  - `SaveChanges`:
    - fills the audit fields from the current user;
    - turns empty strings into `null` and trims the others;
    - turns the delete of an `IIsDeletedEntity` into `IsDeleted = true`.
- **BusinessLogic**
  - `SearchDto` (`Start`, `Length`, `Keyword`, `SortColumn`, `Ascending`).
  - `Pagination<T>`: `new Pagination<T>(query, pageNumber, pageSize)`. It accepts an `IQueryable<T>` or an
    `IEnumerable<T>` (a cached list). It clamps the page values to `PageConfig`, counts, takes one page and fills
    `PageNumber`, `PageSize`, `TotalPages`, `TotalItems` and `Items`.
  - `ICacheService` holds lookup tables: `GetAll<T>()`, `GetCondition<T>(pred)`, `GetOne<T>(pred)`, `Any<T>(pred)`,
    `ClearCache<T>()`. After writing a cached table, call `ClearCache<T>()`.
  - Services are registered in `Server/Configurations/CoreDependencyConfiguration.AddCoreDependencies`.
- **Server**
  - `BaseController(logger, mapper)`: `[Authorize]`, `[ApiController]`, the `Mapper` and `Logger` properties, and
    `InternalServerError(response)`.
  - The envelope: `ExecutionRes` (`Success`, `ErrorCode`, `Error`, `Validates`) -> `ResultRes<T>` (`Result`) ->
    `PaginationResultRes<T>` (`Pagination`: `PaginationRes`).
  - `SearchReq`: defaults to page 1 and 10 rows, trims `Keyword`, limits it to 100 characters.
  - `ModelValidationFilter.ValidateRequest` returns a 400 envelope with `Validates`.
  - One AutoMapper profile per feature in `Mappers/` (`<Feature>Mapper : Profile`).

## 1. Common
```csharp
public static class ProductControllerMS                 // Messages/; "<Feature>.<Action>.<Reason>"
{
    public static class Get
    {
        public const string ProductNotFound = "Product.Get.ProductNotFound";
        public const string UserDoNotHavePermission = "Product.Get.UserDoNotHavePermission";
        public const string InvalidColumnName = "Product.Get.InvalidColumnName";
        public const string Exception = "Product.Get.Exception";
    }

    public static class Create
    {
        public const string CodeAlreadyExisted = "Product.Create.CodeAlreadyExisted";
        public const string CategoryNotFound = "Product.Create.CategoryNotFound";
        public const string Exception = "Product.Create.Exception";
    }

    public static class Update
    {
        public const string ProductNotFound = "Product.Update.ProductNotFound";
        public const string CodeAlreadyExisted = "Product.Update.CodeAlreadyExisted";
        public const string CategoryNotFound = "Product.Update.CategoryNotFound";
        public const string Exception = "Product.Update.Exception";
    }

    public static class Delete
    {
        public const string ProductNotFound = "Product.Delete.ProductNotFound";
        public const string ProductIsStillHaveDependData = "Product.Delete.ProductIsStillHaveDependData";
        public const string Exception = "Product.Delete.Exception";
    }

    public static class ChangeStatus                    // approve, reject, ...: one action, one set of codes
    {
        public const string ProductNotFound = "Product.ChangeStatus.ProductNotFound";
        public const string InvalidStatusTransition = "Product.ChangeStatus.InvalidStatusTransition";
        public const string UserDoNotHavePermission = "Product.ChangeStatus.UserDoNotHavePermission";
        public const string CannotApproveOwnProduct = "Product.ChangeStatus.CannotApproveOwnProduct";
        public const string Exception = "Product.ChangeStatus.Exception";
    }
}

public partial class PermissionConstants
{
    public struct Products
    {
        public const string ViewProducts = "ViewProducts";
        public const string CreateProducts = "CreateProducts";
        public const string UpdateProducts = "UpdateProducts";
        public const string DeleteProducts = "DeleteProducts";
        public const string ApproveProducts = "ApproveProducts";
    }
}
// 1. Add the five to PermissionConstants.All: that registers the policies.
// 2. Add them to RolePolicyConstants.<Role>.AllowedPermissions for each role that gets them: that seeds the role
//    claims, so it needs a migration (section 2). Without step 2 every user gets 403.

public enum ProductStatus                               // Enums/; explicit values from 1, never renumbered
{
    Draft = 1,
    Active = 2,
    Rejected = 3,
}
```

## 2. Data
```csharp
[Table("Products")]
public class Product : BaseEntity, IIsDeletedEntity
{
    [Key]
    [DatabaseGenerated(DatabaseGeneratedOption.Identity)]
    public long Id { get; set; }

    [MaxLength(50)]
    public string Code { get; set; }

    [MaxLength(200)]
    public string Name { get; set; }

    public long CategoryId { get; set; }

    public long? SupplierId { get; set; }

    public ProductStatus Status { get; set; }

    public bool IsDeleted { get; set; }

    public virtual Category Category { get; set; }

    public virtual ICollection<ProductHistory> ProductHistories { get; set; }
}

[Table("ProductHistories")]
public class ProductHistory : BaseEntity, IIsDeletedEntity
{
    [Key]
    [DatabaseGenerated(DatabaseGeneratedOption.Identity)]
    public long Id { get; set; }

    public long ProductId { get; set; }

    public HistoryAction HistoryAction { get; set; }

    [MaxLength(400)]
    public string Note { get; set; }

    public bool IsDeleted { get; set; }

    public virtual Product Product { get; set; }
}
// Category gets the other side: public virtual ICollection<Product> Products { get; set; }

public class ProductConfiguration : IEntityTypeConfiguration<Product>
{
    public void Configure(EntityTypeBuilder<Product> builder)
    {
        builder.HasOne(i => i.Category)
            .WithMany(i => i.Products)
            .HasForeignKey(i => i.CategoryId);

        builder.HasQueryFilter(i => !i.IsDeleted);
    }
}

public class ProductHistoryConfiguration : IEntityTypeConfiguration<ProductHistory>
{
    public void Configure(EntityTypeBuilder<ProductHistory> builder)
    {
        builder.HasOne(i => i.Product)
            .WithMany(i => i.ProductHistories)
            .HasForeignKey(i => i.ProductId);

        builder.HasQueryFilter(i => !i.IsDeleted);
    }
}
// MyDbContext.OnModelCreating:
//     builder.ApplyConfiguration(new ProductConfiguration());
//     builder.ApplyConfiguration(new ProductHistoryConfiguration());
```
```bash
dotnet ef migrations add Add_Product_And_ProductHistory_Table --project <Prefix>.DataAccess --startup-project <Prefix>.Server
dotnet ef migrations script <previous> --idempotent --project <Prefix>.DataAccess --startup-project <Prefix>.Server   # review
```
The same migration carries the new role claims from section 1. Read its SQL before merging.

## 3. Application
```csharp
public class ProductSearchReqDto : SearchDto
{
    public ProductStatus? Status { get; set; }
    public long CurrentUserId { get; set; }                       // set by the controller from the claims
    public string[] CurrentUserRoleClaims { get; set; } = [];
}

public class CreateProductReqDto
{
    public required string Code { get; set; }
    public required string Name { get; set; }
    public long CategoryId { get; set; }
    public long? SupplierId { get; set; }
}

public class UpdateProductReqDto
{
    public long Id { get; set; }                                  // set by the controller from the route
    public required string Code { get; set; }
    public required string Name { get; set; }
    public long CategoryId { get; set; }
    public long? SupplierId { get; set; }
}

public class ChangeProductStatusReqDto
{
    public long Id { get; set; }
    public string? Note { get; set; }
    public ProductStatus Status { get; set; }                     // target status, set by the endpoint
    public long CurrentUserId { get; set; }
    public string[] CurrentUserRoleClaims { get; set; } = [];
}

public class ProductResDto
{
    public long Id { get; set; }
    public string Code { get; set; } = string.Empty;
    public string Name { get; set; } = string.Empty;
    public ProductStatus Status { get; set; }
    public string CategoryName { get; set; } = string.Empty;
    public string? SupplierName { get; set; }
    public long CreatedBy { get; set; }
    public DateTimeOffset CreatedAt { get; set; }
}
```
```csharp
public interface IProductService
{
    Task<Pagination<ProductResDto>> GetAll(ProductSearchReqDto requestDto);

    Task<(string, ProductResDto?)> GetById(long id, long currentUserId, string[] currentUserRoleClaims);

    Task<string> Create(CreateProductReqDto requestDto);

    Task<string> Update(UpdateProductReqDto requestDto);

    Task<string> Delete(long id);

    Task<string> ChangeStatus(ChangeProductStatusReqDto requestDto);
}

public class ProductService(
    IUnitOfWork unitOfWork,
    ICacheService cacheService) : IProductService
{
    public async Task<Pagination<ProductResDto>> GetAll(ProductSearchReqDto requestDto)
    {
        var canSeeDrafts = requestDto.CurrentUserRoleClaims.Contains(PermissionConstants.Products.ApproveProducts);

        var query = from p in await unitOfWork.GetRepository<Product>().QueryAll()
                    join c in await unitOfWork.GetRepository<Category>().QueryAll()
                    on p.CategoryId equals c.Id
                    join s in await unitOfWork.GetRepository<Supplier>().QueryAll()
                    on p.SupplierId equals s.Id into ls
                    from s in ls.DefaultIfEmpty()                  // left join
                    where canSeeDrafts || p.Status != ProductStatus.Draft || p.CreatedBy == requestDto.CurrentUserId
                    select new ProductResDto
                    {
                        Id = p.Id,
                        Code = p.Code,
                        Name = p.Name,
                        Status = p.Status,
                        CategoryName = c.Name,
                        SupplierName = s != null ? s.Name : null,
                        CreatedBy = p.CreatedBy,
                        CreatedAt = p.CreatedAt,
                    };

        if (requestDto.Status.HasValue)
        {
            query = query.Where(i => i.Status == requestDto.Status.Value);
        }

        if (!string.IsNullOrWhiteSpace(requestDto.Keyword))
        {
            var keyword = requestDto.Keyword.Trim();               // case-insensitive collation: no ToLower()
            query = query.Where(i => i.Code.Contains(keyword) || i.Name.Contains(keyword));
        }

        query = string.IsNullOrWhiteSpace(requestDto.SortColumn)
            ? query.OrderBy(i => i.Code)
            : query.ApplySorting(requestDto.SortColumn, requestDto.Ascending);   // unknown column -> exception

        var pagination = new Pagination<ProductResDto>(query, requestDto.Start, requestDto.Length);

        // Extra data for the current page only: one query for the page's ids, never one per row.
        // var ids = pagination.Items.Select(i => i.Id).ToArray();
        // ... QueryCondition(x => ids.Contains(x.ProductId)) ..., then fill pagination.Items in memory.
        return pagination;
    }

    public async Task<(string, ProductResDto?)> GetById(long id, long currentUserId, string[] currentUserRoleClaims)
    {
        var product = await (from p in await unitOfWork.GetRepository<Product>().QueryAll()
                             join c in await unitOfWork.GetRepository<Category>().QueryAll()
                             on p.CategoryId equals c.Id
                             where p.Id == id
                             select new ProductResDto
                             {
                                 Id = p.Id,
                                 Code = p.Code,
                                 Name = p.Name,
                                 Status = p.Status,
                                 CategoryName = c.Name,
                                 CreatedBy = p.CreatedBy,
                                 CreatedAt = p.CreatedAt,
                             }).FirstOrDefaultAsync();
        if (product == null)
        {
            return (ProductControllerMS.Get.ProductNotFound, null);
        }

        var canSeeDrafts = currentUserRoleClaims.Contains(PermissionConstants.Products.ApproveProducts);
        if (product.Status == ProductStatus.Draft && !canSeeDrafts && product.CreatedBy != currentUserId)
        {
            return (ProductControllerMS.Get.UserDoNotHavePermission, null);
        }

        return (string.Empty, product);
    }

    public async Task<string> Create(CreateProductReqDto requestDto)
    {
        var productRepo = unitOfWork.GetRepository<Product>();

        // 1. Validate everything before changing anything.
        if (await productRepo.Any(i => i.Code == requestDto.Code))
        {
            return ProductControllerMS.Create.CodeAlreadyExisted;
        }

        if (!await cacheService.Any<Category>(i => i.Id == requestDto.CategoryId))   // lookup table: from cache
        {
            return ProductControllerMS.Create.CategoryNotFound;
        }

        // 2. Build the entity property by property.
        var product = new Product
        {
            Code = requestDto.Code,
            Name = requestDto.Name,
            CategoryId = requestDto.CategoryId,
            SupplierId = requestDto.SupplierId,
            Status = ProductStatus.Draft,
        };

        // 3. Save once: audit fields are filled here.
        await productRepo.Add(product);
        await unitOfWork.SaveChanges();
        return string.Empty;
    }

    public async Task<string> Update(UpdateProductReqDto requestDto)
    {
        var productRepo = unitOfWork.GetRepository<Product>();
        var product = await productRepo.FindById(requestDto.Id);
        if (product == null)
        {
            return ProductControllerMS.Update.ProductNotFound;
        }

        // Same checks as Create, excluding the row being updated.
        if (await productRepo.Any(i => i.Id != requestDto.Id && i.Code == requestDto.Code))
        {
            return ProductControllerMS.Update.CodeAlreadyExisted;
        }

        if (!await cacheService.Any<Category>(i => i.Id == requestDto.CategoryId))
        {
            return ProductControllerMS.Update.CategoryNotFound;
        }

        product.Code = requestDto.Code;
        product.Name = requestDto.Name;
        product.CategoryId = requestDto.CategoryId;
        product.SupplierId = requestDto.SupplierId;

        await productRepo.Update(product);
        await unitOfWork.SaveChanges();
        return string.Empty;
    }

    public async Task<string> Delete(long id)
    {
        var productRepo = unitOfWork.GetRepository<Product>();
        var product = await productRepo.FindById(id);
        if (product == null)
        {
            return ProductControllerMS.Delete.ProductNotFound;
        }

        // Soft delete does not cascade: check every table that references the row.
        if (await unitOfWork.GetRepository<OrderLine>().Any(i => i.ProductId == id))
        {
            return ProductControllerMS.Delete.ProductIsStillHaveDependData;
        }

        await productRepo.Delete(product);              // becomes IsDeleted = true in SaveChanges
        await unitOfWork.SaveChanges();
        return string.Empty;
    }

    public async Task<string> ChangeStatus(ChangeProductStatusReqDto requestDto)
    {
        var productRepo = unitOfWork.GetRepository<Product>();
        var product = await productRepo.FindById(requestDto.Id);
        if (product == null)
        {
            return ProductControllerMS.ChangeStatus.ProductNotFound;
        }

        var history = new ProductHistory
        {
            ProductId = product.Id,
            Note = requestDto.Note,
        };

        // One case per target status: allowed source state, who may do it, the history action.
        switch (requestDto.Status)
        {
            case ProductStatus.Active:
                {
                    if (product.Status != ProductStatus.Draft)
                    {
                        return ProductControllerMS.ChangeStatus.InvalidStatusTransition;
                    }

                    if (!requestDto.CurrentUserRoleClaims.Contains(PermissionConstants.Products.ApproveProducts))
                    {
                        return ProductControllerMS.ChangeStatus.UserDoNotHavePermission;
                    }

                    if (product.CreatedBy == requestDto.CurrentUserId)
                    {
                        return ProductControllerMS.ChangeStatus.CannotApproveOwnProduct;
                    }

                    history.HistoryAction = HistoryAction.Approved;
                    break;
                }

            case ProductStatus.Rejected:
                {
                    if (product.Status != ProductStatus.Draft)
                    {
                        return ProductControllerMS.ChangeStatus.InvalidStatusTransition;
                    }

                    if (!requestDto.CurrentUserRoleClaims.Contains(PermissionConstants.Products.ApproveProducts))
                    {
                        return ProductControllerMS.ChangeStatus.UserDoNotHavePermission;
                    }

                    history.HistoryAction = HistoryAction.Rejected;
                    break;
                }

            default:
                return ProductControllerMS.ChangeStatus.InvalidStatusTransition;
        }

        product.Status = requestDto.Status;
        await productRepo.Update(product);
        await unitOfWork.GetRepository<ProductHistory>().Add(history);
        // Notifications for the next actor are added here too, before the single save.

        await unitOfWork.SaveChanges();                 // one SaveChanges = one transaction
        return string.Empty;
    }
}
// CoreDependencyConfiguration.AddCoreDependencies: collection.AddScoped<IProductService, ProductService>();
```

**Explicit transaction: only when one SaveChanges is not enough** (several SaveChanges, or a value read inside the
operation decides what is written). The team's shape, inside the execution strategy (the service then also injects
`ILogger<ProductService> logger`):
```csharp
var errorCode = string.Empty;
var strategy = unitOfWork.DbContext.Database.CreateExecutionStrategy();
await strategy.ExecuteAsync(async () =>
{
    await using var transaction = await unitOfWork.DbContext.Database.BeginTransactionAsync(IsolationLevel.ReadCommitted);
    try
    {
        // ... first SaveChanges, read the generated values, second SaveChanges ...
        await transaction.CommitAsync();
    }
    catch (Exception ex)
    {
        await transaction.RollbackAsync();
        logger.LogError(ex, "Create product failed");
        errorCode = ProductControllerMS.Create.Exception;  // or a "<Action>Failed" code for this case
    }
    // No unitOfWork.Dispose() here: the DI scope owns it.
});
return errorCode;
```

## 4. Presentation
```csharp
public class ProductSearchReq : SearchReq
{
    [EnumDataType(typeof(ProductStatus))]
    public ProductStatus? Status { get; set; }
}

public class CreateProductReq
{
    [Required]
    [MaxLength(50)]
    public required string Code { get; set; }

    [Required]
    [MaxLength(200)]
    public required string Name { get; set; }

    [Range(1, long.MaxValue)]
    public long CategoryId { get; set; }

    public long? SupplierId { get; set; }
}

public class UpdateProductReq                            // its own class; no Id: it comes from the route
{
    [Required]
    [MaxLength(50)]
    public required string Code { get; set; }

    [Required]
    [MaxLength(200)]
    public required string Name { get; set; }

    [Range(1, long.MaxValue)]
    public long CategoryId { get; set; }

    public long? SupplierId { get; set; }
}

public class RejectProductReq
{
    [Required]
    [MaxLength(400)]
    public required string Note { get; set; }
}

public class ProductRes
{
    public long Id { get; set; }
    public string? Code { get; set; }
    public string? Name { get; set; }
    public ProductStatus Status { get; set; }
    public string? CategoryName { get; set; }
    public string? SupplierName { get; set; }
    public DateTimeOffset CreatedAt { get; set; }
}

public class ProductMapper : Profile                    // Mappers/ProductMapper.cs
{
    public ProductMapper()
    {
        CreateMap<ProductResDto, ProductRes>();
        CreateMap<ProductSearchReq, ProductSearchReqDto>();
        CreateMap<CreateProductReq, CreateProductReqDto>();
        CreateMap<UpdateProductReq, UpdateProductReqDto>();
    }
}
```
```csharp
[ApiVersion("1.0")]
[Route("api/v{version:apiVersion}/products")]
public class ProductController(
    ILogger<ProductController> logger,
    IMapper mapper,
    IProductService productService) : BaseController(logger, mapper)
{
    [HttpGet]
    [Authorize(Policy = PermissionConstants.Products.ViewProducts)]
    [ProducesResponseType(typeof(PaginationResultRes<List<ProductRes>>), StatusCodes.Status200OK)]
    public async Task<IActionResult> GetAll([FromQuery] ProductSearchReq searchReq)
    {
        var response = new PaginationResultRes<List<ProductRes>>();

        try
        {
            var searchDto = Mapper.Map<ProductSearchReqDto>(searchReq);
            searchDto.CurrentUserId = this.User.Claims.GetUserId();
            searchDto.CurrentUserRoleClaims = this.User.Claims.GetUserRoleClaims();
            var result = await productService.GetAll(searchDto);
            response.Result = Mapper.Map<List<ProductRes>>(result.Items);
            response.Pagination = new PaginationRes()
            {
                PageNumber = result.PageNumber,
                PageSize = result.PageSize,
                TotalPages = result.TotalPages,
                TotalItems = result.TotalItems,
            };
            response.Success = true;
            return Ok(response);
        }
        catch (InvalidFilterCriteriaException)          // user-supplied SortColumn is untrusted
        {
            response.ErrorCode = ProductControllerMS.Get.InvalidColumnName;
            return BadRequest(response);
        }
        catch (Exception ex)
        {
            response.ErrorCode = ProductControllerMS.Get.Exception;
            Logger.LogError(ex, "Get all products failed");
            return InternalServerError(response);
        }
    }

    [HttpGet]
    [Route("{id}")]
    [Authorize(Policy = PermissionConstants.Products.ViewProducts)]
    [ProducesResponseType(typeof(ResultRes<ProductRes>), StatusCodes.Status200OK)]
    public async Task<IActionResult> GetById([FromRoute] long id)
    {
        var response = new ResultRes<ProductRes>();

        try
        {
            var (errorCode, result) = await productService.GetById(
                id, this.User.Claims.GetUserId(), this.User.Claims.GetUserRoleClaims());
            if (!string.IsNullOrWhiteSpace(errorCode))
            {
                response.ErrorCode = errorCode;
                return BadRequest(response);
            }

            response.Result = Mapper.Map<ProductRes>(result!);   // not null when errorCode is empty
            response.Success = true;
            return Ok(response);
        }
        catch (Exception ex)
        {
            response.ErrorCode = ProductControllerMS.Get.Exception;
            Logger.LogError(ex, "Get product {ProductId} failed", id);
            return InternalServerError(response);
        }
    }

    [HttpPut]
    [Route("{id}")]
    [Authorize(Policy = PermissionConstants.Products.UpdateProducts)]
    [ProducesResponseType(typeof(ResultRes<string>), StatusCodes.Status200OK)]
    public async Task<IActionResult> Update([FromRoute] long id, [FromBody] UpdateProductReq request)
    {
        var response = new ResultRes<string>();

        try
        {
            request = (UpdateProductReq)request.TrimData();
            var requestDto = Mapper.Map<UpdateProductReqDto>(request);
            requestDto.Id = id;
            var errorCode = await productService.Update(requestDto);
            if (!string.IsNullOrWhiteSpace(errorCode))
            {
                response.ErrorCode = errorCode;
                return BadRequest(response);
            }

            response.Success = true;
            return Ok(response);
        }
        catch (Exception ex)
        {
            response.ErrorCode = ProductControllerMS.Update.Exception;
            Logger.LogError(ex, "Update product {ProductId} failed", id);
            return InternalServerError(response);
        }
    }

    [HttpPut]
    [Route("{id}/approve")]
    [ProducesResponseType(typeof(ResultRes<string>), StatusCodes.Status200OK)]
    public async Task<IActionResult> Approve([FromRoute] long id)
    {
        var response = new ResultRes<string>();

        try
        {
            var requestDto = new ChangeProductStatusReqDto
            {
                Id = id,
                Status = ProductStatus.Active,
                CurrentUserId = this.User.Claims.GetUserId(),
                CurrentUserRoleClaims = this.User.Claims.GetUserRoleClaims(),
            };
            var errorCode = await productService.ChangeStatus(requestDto);
            if (!string.IsNullOrWhiteSpace(errorCode))
            {
                response.ErrorCode = errorCode;
                return BadRequest(response);
            }

            response.Success = true;
            return Ok(response);
        }
        catch (Exception ex)
        {
            response.ErrorCode = ProductControllerMS.ChangeStatus.Exception;
            Logger.LogError(ex, "Approve product {ProductId} failed", id);
            return InternalServerError(response);
        }
    }

    // Reject: [Route("{id}/reject")], [FromBody] RejectProductReq, Status = ProductStatus.Rejected, Note = request.Note.
    // Create: [HttpPost], CreateProducts, TrimData, Map<CreateProductReqDto>.
    // Delete: [HttpDelete] + [Route("{id}")], DeleteProducts.
    // All of them: same try/catch, with the action's own Exception code.
}
```
Status endpoints carry no policy attribute: who may change the status depends on the row, so the service decides
and returns `UserDoNotHavePermission`.

## 5. Tests (`tests/<Prefix>.Tests`)
The reference repository has no test project yet; this is the shape for the first one (rules in `testing.md`).
`DatabaseFixture` is a helper written once per solution.
```csharp
public class ProductServiceTests(DatabaseFixture db) : IClassFixture<DatabaseFixture>
{
    [Fact]
    [Trait("AC", "AC-2")]
    public async Task Create_ReturnsCodeAlreadyExisted_WhenAnotherProductHasTheCode()
    {
        // Arrange
        var service = db.CreateService<IProductService>();      // new scope = new unit of work
        await service.Create(new CreateProductReqDto { Code = "P001", Name = "A", CategoryId = db.CategoryId });

        // Act
        var errorCode = await service.Create(new CreateProductReqDto { Code = "P001", Name = "B", CategoryId = db.CategoryId });

        // Assert
        Assert.Equal(ProductControllerMS.Create.CodeAlreadyExisted, errorCode);
    }
}
```
`DatabaseFixture`:
- starts the database engine with Testcontainers and applies the migrations;
- builds the same service registrations as the API, with a fake `IHttpContextAccessor` user so the audit fields
  get filled;
- seeds the lookup data and resets data between tests.

Write one test per error code, plus the success path. Endpoint tests (`WebApplicationFactory<Program>`) check the
envelope and the 403 when the permission is missing.

## 6. Done when
- [ ] Error codes (with `Exception` per action), enums, permissions in `PermissionConstants.All` and in the roles'
      `AllowedPermissions`.
- [ ] Entity, configuration (navigation, query filter), `ApplyConfiguration` in `MyDbContext`, migration created and
      its SQL reviewed (tables and role claims).
- [ ] Service registered; reads are joins + `select new ...ResDto`; one `SaveChanges` per operation; a write to a
      cached table is followed by `ClearCache<T>()`.
- [ ] Controller: try/catch per action, trims, maps, calls one service method, wraps the envelope; ids from the
      route; user from the claims.
- [ ] A test per error code and the success path; `dotnet build` and `dotnet test` pass.

## 7. Where this file differs from the reference code, and why
| Reference code does | This file does | Why |
|---|---|---|
| `Logger.LogError("... {ex}", ex)` | `Logger.LogError(ex, "...")` | The exception is kept as a structured exception (stack trace, OpenTelemetry), not as text. |
| `Keyword.ToLower()` and `Column.ToLower().Contains(...)` | `Contains(keyword)` | MySQL's default collation already ignores case, and `LOWER(column)` cannot use an index. |
| `unitOfWork.Dispose()` in a transaction's `finally` | no dispose | The scoped unit of work is disposed by DI. Disposing it early breaks any later use in the same request. |
| AutoMapper `Entity -> ResDto` for some reads | projection with `select new ...ResDto` | Only the needed columns are read. The entity never leaves the service. |
| no tests | section 5 | Every error code gets a test. |

Still as in the reference, and recorded as a solution-level improvement:
- `Pagination<T>` counts and reads synchronously.
- Repository and service methods take no `CancellationToken`.

Change these once, for the whole solution, never inside one feature.
