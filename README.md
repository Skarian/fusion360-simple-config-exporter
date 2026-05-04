# Simple Config Exporter for Fusion 360

Export parameter-driven component configs from Fusion 360 as STEP files or read-only Fusion cloud files.

I built this because Fusion 360's hobby plan does not include native Configurations, one of the best parts of parametric design. This is a simplified alternative that lets me export reusable files from a base template with specific parameter values set, then bring them into other designs.

The read-only Fusion file export is especially useful because those generated files do not hit my editable document limit.

![Simple Config Exporter running in Fusion 360](docs/assets/simple-config-exporter.png)

## Export Modes

- **STEP Files**: local `.step` files in a folder you choose
- **Fusion Files (Read-Only)**: Fusion cloud files in a `variants` subfolder beside the saved parent design, marked read-only after export

## Install

1. Open Fusion 360
2. Go to **Utilities > Add-Ins**
3. Click **Add from device**
4. Select the folder:

   ```text
   addins/SimpleConfigExporter
   ```

5. Select `SimpleConfigExporter` in the add-ins list
6. Click **Run**

The add-in command appears in Fusion's Add-Ins menu as **Export Configs**.

## Use

1. Open a Fusion design
2. Go to **Utilities > Add-Ins**
3. Click **Add-Ins**
4. Click **Export Configs**
5. Choose a component from the **Component** dropdown
6. Click **Add Parameter**
7. Choose a user parameter in the popup
8. Add more parameters as needed
9. Edit config names and parameter expressions in the table
10. Click **Add Config** to add more rows
11. Use the `x` buttons to remove parameter columns or config rows
12. Choose **STEP Files** or **Fusion Files (Read-Only)** from **Export Mode**
13. For **STEP Files**, enter an output folder or click **Choose**
14. Click **Export STEP** or **Save Fusion Files**

The add-in restores the original user parameter expressions after export.

## Configuration Values

Values are assigned as Fusion parameter expressions, so units and formulas work normally.

Example values for a `width` parameter:

| Config name | Value |
| --- | --- |
| `small` | `25 mm` |
| `large` | `50 mm` |

## Fusion Files (Read-Only)

Fusion Files mode requires the parent design to already be saved to Fusion cloud.

For each config, the add-in:

1. Applies the config parameter expressions
2. Creates or reuses a `variants` folder in the same Fusion cloud folder as the parent design
3. Saves the selected component as a Fusion cloud file named `<component> - <config>`
4. Opens the saved file and runs Fusion's native **Make Read-Only** command
5. Closes the saved file and returns to the parent design

Fusion cloud search and folder results can lag after export. The files can take 5-10 minutes to appear consistently in Fusion search.

Fusion may also freeze or feel unresponsive during this export mode. That is expected: the add-in has to save, open, mark read-only, and close each generated Fusion file.

## Notes

- Component choices are filtered to components with at least one B-Rep body
- STEP files are named `<component> - <config>.step`
- Fusion files are named `<component> - <config>`
- Original parameter expressions are restored after export
- A timestamped run log is shown during export
