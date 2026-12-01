let
    Lakehouse = Lakehouse.Contents([HierarchicalNavigation = null, EnableVorder = true, OutputMetadataRefresh = true]),
    Workspace = Lakehouse{[workspaceId = "6e107ded-9300-4274-a3af-9ca212441d27"]}[Data],
    Bronze = Workspace{[lakehouseId = "d09c7e6f-8019-4094-b646-005b9957c284"]}[Data],
    Files = Bronze{[Id = "Files", ItemKind = "Folder"]}[Data],
    ConfigFile = Files{[Name = "config"]}[Content]{[Name = "sources.json"]}[Content],
    Config = Json.Document(ConfigFile),
    Cfg = Config[weather],
    Months = Config[taxi][months],
    StartDate = List.Min(Months) & "-01",
    EndDate = Date.ToText(Date.EndOfMonth(Date.FromText(List.Max(Months) & "-01")), [Format = "yyyy-MM-dd", Culture = "en-US"]),
    Response = Json.Document(Web.Contents(Cfg[base_url], [
        RelativePath = Cfg[path],
        Query = [
            latitude = Number.ToText(Cfg[location][lat], "G", "en-US"),
            longitude = Number.ToText(Cfg[location][lon], "G", "en-US"),
            start_date = StartDate,
            end_date = EndDate,
            daily = Text.Combine(Cfg[daily_variables], ","),
            timezone = Cfg[timezone]]])),
    Daily = Response[daily],
    Result = Table.FromColumns(
        {Daily[time]} & List.Transform(Cfg[daily_variables], (v) => Record.Field(Daily, v)),
        {"date"} & Cfg[daily_variables]),
    Typed = Table.TransformColumnTypes(Result,
        {{"date", type text}} & List.Transform(Cfg[daily_variables], (v) => {v, type nullable number})),
    WithSource = Table.AddColumn(Typed, "source", each "open-meteo", type text),
    WithLoadTs = Table.AddColumn(WithSource, "load_ts",
        each DateTimeZone.RemoveZone(DateTimeZone.FixedUtcNow()), type datetime)
in
    WithLoadTs
