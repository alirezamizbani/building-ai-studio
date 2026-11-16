open System
open System.Globalization
open System.Text.Json
open Hywe.Core

// This executable adapts real public Core functions; it contains no layout algorithm.
CultureInfo.CurrentCulture <- CultureInfo.InvariantCulture
CultureInfo.CurrentUICulture <- CultureInfo.InvariantCulture
let xyz h = let x,y,z = Hexel.hxlCrd h in [|x;y;z|]
let xy (x,y) = [|x;y|]

try
    use input = JsonDocument.Parse(Console.In.ReadToEnd())
    let syntax = input.RootElement.GetProperty("hywe").GetString()
    if String.IsNullOrWhiteSpace syntax || syntax.Length > 8192 then
        invalidArg "hywe" "Expected a bounded nonempty HYWE string"
    let blocks = Lexel.processFullString syntax
    if blocks.IsEmpty then invalidArg "hywe" "Lexel parsed no blocks"
    let cxls, bounds, elevations, ratios =
        Zaxel.generateMultiLevelLayout syntax "0" [||] None None None
    let rooms = cxls |> Array.map (fun c ->
        let _,_,z = Hexel.hxlCrd c.Base
        {| id = Coxel.prpVlu c.Rfid
           label = Coxel.prpVlu c.Name
           reportedCellCount = int (Coxel.prpVlu c.Size)
           sequence = Hexel.sqnToString c.Seqn
           baseGrid = xyz c.Base
           cellsGrid = c.Hxls |> Array.map xyz
           perimeterGrid = Coxel.cxlPrm c z |> Goxel.cleanPolygon c.Seqn |> Array.map xy |})
    let adjacency = cxls |> Array.groupBy (fun c -> let _,_,z = Hexel.hxlCrd c.Base in z)
                         |> Array.map (fun (z,cs) ->
                             let _, matrix = Coxel.cxlAdj cs
                             {| levelIndex = z; ids = cs |> Array.map (fun c -> Coxel.prpVlu c.Rfid)
                                matrix = matrix |})
    let parsed = blocks |> List.map (function
        | Lexel.Level b -> {| marker=b.Marker; kind="level"; entry=b.Attributes.Entry;
                             elevation=b.Attributes.Level; thickness=b.Attributes.Thickness |}
        | Lexel.Nest b -> {| marker=b.Marker; kind="nest"; entry=b.Attributes.Entry;
                            elevation=b.Attributes.Level; thickness=b.Attributes.Thickness |})
    let output = {| engine="Hywe.Core"; upstream="e7f394c50c3e924cd7d879ab2f0121c45bc03dd0";
                   rooms=rooms; adjacency=adjacency; parsed=parsed;
                   boundariesGrid=(bounds |> Array.map (Array.map (Array.map xy)));
                   elevations=elevations; ratios=ratios |}
    Console.Out.WriteLine(JsonSerializer.Serialize output)
with ex ->
    Console.Error.WriteLine(ex.ToString())
    Environment.ExitCode <- 1
