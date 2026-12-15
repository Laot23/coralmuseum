# Game Data Extract

Raw DataTable exports from the Coral Island game files (`ProjectCoral-WindowsNoEditor.pak`),
serialized to JSON using UAssetAPI. These are the game's source of truth for item and museum data.

---

## Files

| File | Description |
|------|-------------|
| `DT_FishDonationList.json` | 69 fish accepted by the museum (item IDs + display data) |
| `DT_BugsDonationList.json` | Bugs/insects accepted by the museum |
| `DT_ArtifactDonationList.json` | Artifacts accepted by the museum |
| `DT_FossilDonationList.json` | Fossils accepted by the museum |
| `DT_GemsDonationList.json` | Gems accepted by the museum |
| `DT_OceanCritterDonationList.json` | Ocean critters accepted by the museum |
| `DT_Fish.json` | Full fish data (spawn seasons, locations, difficulty, etc.) |
| `DT_BugsAndInsects.json` | Full bug/insect data |
| `DT_OceanCritter.json` | Full ocean critter data |
| `DT_InventoryItems.json` | **56 MB** — the complete inventory item database (names, prices, categories, icons, quality variants) |

Each row in the donation lists has an `itemID` field (e.g. `item_72030`) that cross-references
a row in `DT_InventoryItems` for the full item details.

---

## How this was extracted

### Prerequisites

- **repak v0.2.3** — CLI tool for reading/extracting Unreal Engine `.pak` files
  - https://github.com/trumank/repak/releases/tag/v0.2.3
  - Windows binary: `repak_cli-x86_64-pc-windows-msvc.zip`
- **UAssetAPI v1.1.0** — .NET library for deserializing UE4 `.uasset` files to JSON
  - https://github.com/atenfyr/UAssetAPI/releases/tag/v1.1.0
  - Download: `UAssetAPI-v1.1.0.zip` (contains `UAssetAPI.dll`)
- **Newtonsoft.Json.dll** — required dependency for UAssetAPI (can be obtained from the
  UABEA release: https://github.com/nesrak1/UABEA/releases)

### Step 1 — Find the AES encryption key

The pak file is AES-256 encrypted. The key is embedded in the game executable and is
also documented in the Coral Island modding community:

```
0xCC1EDF819B345623707FE7BFF2B6A3F24F48F5AAEE8070E217428607BD21C227
```

Source: [Coral Island Retexture Guide on Nexus Mods](https://forums.nexusmods.com/topic/13501441-coral-island-retexture-guide/)

To extract it yourself from the executable (`ProjectCoral-Win64-Shipping.exe`), use
**AESDumpster** (drag the `.exe` onto `AESDumpster-Win64.exe`).

### Step 2 — List pak contents

```bash
repak --aes-key 0xCC1EDF819B345623707FE7BFF2B6A3F24F48F5AAEE8070E217428607BD21C227 \
  list ProjectCoral-WindowsNoEditor.pak
```

Filter for DataTables by piping through grep for `DT_`.

### Step 3 — Unpack target files

```bash
repak --aes-key 0xCC1EDF819B345623707FE7BFF2B6A3F24F48F5AAEE8070E217428607BD21C227 \
  unpack ProjectCoral-WindowsNoEditor.pak \
  --output ./extracted \
  --include "ProjectCoral/Content/ProjectCoral/Museum/Data/" \
  --include "ProjectCoral/Content/ProjectCoral/Core/Data/DT_InventoryItems.uasset" \
  --include "ProjectCoral/Content/ProjectCoral/Core/Data/DT_InventoryItems.uexp" \
  --include "ProjectCoral/Content/ProjectCoral/Data/Fish/DT_Fish.uasset" \
  --include "ProjectCoral/Content/ProjectCoral/Data/Fish/DT_Fish.uexp" \
  --include "ProjectCoral/Content/ProjectCoral/Bugs/DT_BugsAndInsects.uasset" \
  --include "ProjectCoral/Content/ProjectCoral/Bugs/DT_BugsAndInsects.uexp" \
  --include "ProjectCoral/Content/ProjectCoral/Bugs/Diving/DT_OceanCritter.uasset" \
  --include "ProjectCoral/Content/ProjectCoral/Bugs/Diving/DT_OceanCritter.uexp"
```

### Step 4 — Serialize .uasset files to JSON (PowerShell + UAssetAPI)

Place `UAssetAPI.dll` and `Newtonsoft.Json.dll` in the same folder, then run this in
PowerShell:

```powershell
Add-Type -Path ".\Newtonsoft.Json.dll" -ErrorAction SilentlyContinue
$asm = [System.Reflection.Assembly]::LoadFrom(".\UAssetAPI.dll")

$uassetType = $asm.GetType("UAssetAPI.UAsset")
$evType     = $asm.GetType("UAssetAPI.UnrealTypes.EngineVersion")
$ue427      = [Enum]::Parse($evType, "VER_UE4_27")
$ctor       = $uassetType.GetConstructors() | Where-Object {
    ($_.GetParameters()).Count -eq 4 -and
    ($_.GetParameters())[0].ParameterType.Name -eq "String"
} | Select-Object -First 1

foreach ($uasset in Get-ChildItem ".\extracted" -Recurse -Filter "*.uasset") {
    $asset = $ctor.Invoke(@($uasset.FullName, $ue427, $null, 0))
    $json  = $asset.SerializeJson($true)
    [System.IO.File]::WriteAllText(".\json\$($uasset.BaseName).json", $json)
    Write-Output "Exported: $($uasset.Name)"
}
```

No .NET SDK needed — PowerShell 7 ships with the .NET runtime, which is sufficient to
load and call the library.

### Game version

Extracted from Coral Island build dated **2026-11-30** (Steam,
`ProjectCoral-Win64-Shipping.exe`). The pak format is Unreal Engine 4.27 (`VER_UE4_27`).
