# Excel import and export

How the reference monolith imports and exports lists with ClosedXML. Follow this shape for every feature that needs
it.

## Pieces
- **Template:**
  - `wwwroot/excels/<Feature>_Template.xlsx`, named in `GlobalConstants.ExcelTemplate`.
  - Row 1 holds the headers. Extra sheets hold the allowed values of each enum or lookup, as dropdowns
    (`ExcelHelper.ListValidation`).
- **Request:** `Import<Feature>Req` with `[Required]`, `[AllowedExtensions([GlobalConstants.Files.ExcelExtension])]`,
  `[ValidateFileSize(GlobalConstants.Files.MaxSize)]` on `IFormFile File`.
  - The controller maps it to `Import<Feature>ReqDto` and binds it with `[FromForm]`.
- **Error codes:** in `<Feature>ControllerMS.ImportExcel`:
  - `InvalidFormat`, `FileNoData`, one `Validate<Field>Failed` per column, rule codes (`CannotDeleteDefaultData`,
    `<Feature>IsStillHaveDependData`), and `Exception`.
  - `ExportExcel` has `Exception`.
- **Endpoints:**
  - `GET export-template-excel` (the empty template);
  - `GET export-excel` (current data, with the list filters);
  - `POST import-excel`.

## Import: service
1. Open the template from `webHostEnvironment.WebRootPath` and the uploaded file.
   - Compare the headers with `ExcelHelper.CompareRowHeaders(templateSheet, 1, sheet, 1)`: on a mismatch, return
     `InvalidFormat`.
2. No row after the header -> `FileNoData`.
3. Load the existing rows once (cache for lookup tables, else one query). Never query inside the row loop.
4. For each non-empty row:
   - read the cells into an `Import<Feature>DataDto`;
   - validate each column like the request model would (required, length, duplicate inside the file, enum or lookup
     exists). Return the column's `Validate<Field>Failed` at the first failure.
5. Match each row on the business key (`Code`):
   - unknown key -> insert;
   - known key -> update;
   - delete column set to `x` -> delete (check default data and dependent rows first).
6. `Add`/`Update`/`Delete` the three lists, then one `SaveChanges`. Call `ClearCache<T>()` if the table is cached.

## Export: service
- Open the template, write one row per item from row 2 (`sheet.Cell($"B{row}").Value = ...`).
- `sheet.Columns().AdjustToContents()`, then save to a `MemoryStream` and return `byte[]`.
- Export uses the same filters and sorting as the list, without paging.

## Export: controller
```csharp
var bytes = await productService.ExportExcel(requestDto);
return new FileContentResult(bytes, GlobalConstants.Files.ExcelContentType)
{
    FileDownloadName = $"Products_{DateTimeHelper.GetDt().ToFormat(DateTimeFormats.DateTime2)}.xlsx",
};
```
On failure the action returns the `ExportExcel.Exception` envelope with `InternalServerError`, like any other action.

## Tests
One test per import error code, with a small `.xlsx` built in the test:
- wrong header;
- empty file;
- one bad cell per column;
- the delete rules.

Then one test for insert + update + delete in a single file.
