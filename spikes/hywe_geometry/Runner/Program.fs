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
           webMidpointsGrid = WebGeometry.svgCxlPrm c z |> Array.map (fun (x,y) -> [|x;y|])
           webPerimeterGrid = WebGeometry.svgCxlPrm c z |> WebGeometry.svgCleanPolygon c.Seqn |> Array.map (fun p -> let x,y = WebGeometry.svgToCartesian c.Seqn p in [|x;y|])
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
    let requestedNodes = blocks |> List.collect (function
        | Lexel.Level b -> b.Tree |> List.collect id
        | Lexel.Nest b -> b.Tree |> List.collect id)
                               |> List.distinctBy (fun n -> n.Id)
                               |> List.map (fun n -> {|id=n.Id; weight=n.Area; label=n.Label|})
    let parent = cxls.[0]
    let _,_,parentZ = Hexel.hxlCrd parent.Base
    let rebased = { parent with Base = Hexel.AV(let x,y,_ = Hexel.hxlCrd parent.Base in x,y,parentZ+1);
                               Hxls = parent.Hxls |> Array.map (fun h -> let x,y,_ = Hexel.hxlCrd h in Hexel.AV(x,y,parentZ+1)) }
    let boundaryProbe = {| parentLevel = parentZ;
                           atParentLevel = Coxel.cxlPrm parent parentZ |> Array.map xy;
                           atUpperLevel = Coxel.cxlPrm parent (parentZ+1) |> Array.map xy;
                           afterRebase = Coxel.cxlPrm rebased (parentZ+1) |> Array.map xy |}
    let countProbes = [|1..4|] |> Array.map (fun n ->
        let seed = Hexel.AV(10,8,0)
        let c = Coxel.coxel Hexel.VRCCNE 0 [|seed, Coxel.Refid "probe", Coxel.Count n, Coxel.Label "probe"|] [||] |> Array.head
        let root, _ = Coxel.createBaseCoxel Hexel.VRCCNE 0 "10,8" seed (Coxel.Refid "root") (Coxel.Count n) (Coxel.Label "root") [||] None
        {| rootReportedCount=int (Coxel.prpVlu root.Size); rootOwnedHxlsCount=root.Hxls.Length;
           nativeCoreGrid=Coxel.cxlPrm c 0 |> Goxel.cleanPolygon c.Seqn |> Array.map xy
           nativeWebGrid=WebGeometry.svgCxlPrm c 0 |> WebGeometry.svgCleanPolygon c.Seqn |> Array.map (fun p -> let x,y = WebGeometry.svgToCartesian c.Seqn p in [|x;y|])
           suppliedCount=n; reportedCount=int (Coxel.prpVlu c.Size); baseGrid=xyz c.Base; hxls=c.Hxls |> Array.map xyz |})
    let output = {| engine="Hywe.Core"; upstream="e7f394c50c3e924cd7d879ab2f0121c45bc03dd0";
                   rooms=rooms; requestedNodes=requestedNodes; adjacency=adjacency; boundaryProbe=boundaryProbe; countProbes=countProbes; parsed=parsed;
                   boundariesGrid=(bounds |> Array.map (Array.map (Array.map xy)));
                   elevations=elevations; ratios=ratios |}
    Console.Out.WriteLine(JsonSerializer.Serialize output)
with ex ->
    Console.Error.WriteLine(ex.ToString())
    Environment.ExitCode <- 1
