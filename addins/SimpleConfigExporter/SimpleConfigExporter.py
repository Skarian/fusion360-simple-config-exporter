import adsk.core
import adsk.fusion
import json
import os
import re
import traceback


ADDIN_ID = 'nskaria_SimpleConfigExporter'
COMMAND_ID = ADDIN_ID + '_show_palette'
PALETTE_ID = ADDIN_ID + '_palette'
COMMAND_NAME = 'Export Configs'
COMMAND_DESCRIPTION = 'Open the config exporter.'
WORKSPACE_ID = 'FusionSolidEnvironment'
PANEL_IDS = ('SolidScriptsAddinsPanel', 'ToolsScriptsAddinsPanel')

handlers = []
palette = None
last_output_folder = os.path.join(os.path.expanduser('~'), 'Desktop', 'fusion-config-exports')


class VariantRow:
    def __init__(self, name, values):
        self.name = name
        self.values = values


def run(context):
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        command_definition = ui.commandDefinitions.itemById(COMMAND_ID)
        if not command_definition:
            command_definition = ui.commandDefinitions.addButtonDefinition(
                COMMAND_ID,
                COMMAND_NAME,
                COMMAND_DESCRIPTION,
            )

        created_handler = CommandCreatedHandler()
        command_definition.commandCreated.add(created_handler)
        handlers.append(created_handler)

        panel = _toolbar_panel(ui)
        if panel and not panel.controls.itemById(COMMAND_ID):
            panel.controls.addCommand(command_definition)
    except Exception:
        _message(traceback.format_exc())


def stop(context):
    try:
        global palette, last_output_folder

        app = adsk.core.Application.get()
        ui = app.userInterface

        existing_palette = ui.palettes.itemById(PALETTE_ID)
        if existing_palette:
            existing_palette.deleteMe()
        palette = None
        last_output_folder = os.path.join(os.path.expanduser('~'), 'Desktop', 'fusion-config-exports')

        panel = _toolbar_panel(ui)
        if panel:
            control = panel.controls.itemById(COMMAND_ID)
            if control:
                control.deleteMe()

        command_definition = ui.commandDefinitions.itemById(COMMAND_ID)
        if command_definition:
            command_definition.deleteMe()
    except Exception:
        _message(traceback.format_exc())


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            command = args.command
            execute_handler = CommandExecuteHandler()
            command.execute.add(execute_handler)
            handlers.append(execute_handler)
        except Exception:
            _message(traceback.format_exc())


class CommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            show_palette()
        except Exception:
            _message(traceback.format_exc())


class PaletteIncomingHandler(adsk.core.HTMLEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            event_args = adsk.core.HTMLEventArgs.cast(args)
            response = handle_palette_action(event_args.action, event_args.data)
            event_args.returnData = json.dumps(response)
        except Exception:
            event_args.returnData = json.dumps({
                'ok': False,
                'error': traceback.format_exc(),
            })


class PaletteClosedHandler(adsk.core.UserInterfaceGeneralEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        global palette
        palette = None


def show_palette():
    global palette

    app = adsk.core.Application.get()
    ui = app.userInterface

    existing_palette = ui.palettes.itemById(PALETTE_ID)
    if existing_palette:
        existing_palette.deleteMe()

    html_path = palette_html_file()
    palette = ui.palettes.add(
        PALETTE_ID,
        'Simple Config Exporter',
        html_path,
        True,
        True,
        True,
        980,
        620,
        False,
    )
    if not palette:
        raise RuntimeError('Failed to create Simple Config Exporter palette.')

    incoming_handler = PaletteIncomingHandler()
    palette.incomingFromHTML.add(incoming_handler)
    handlers.append(incoming_handler)

    closed_handler = PaletteClosedHandler()
    palette.closed.add(closed_handler)
    handlers.append(closed_handler)

    palette.isVisible = True
    send_initial_state()


def palette_html_file():
    output_path = os.path.join(os.path.dirname(__file__), 'palette.generated.html')
    with open(output_path, 'w', encoding='utf-8') as output_file:
        output_file.write(palette_html_document())
    return 'palette.generated.html'


def palette_html_document():
    palette_dir = os.path.join(os.path.dirname(__file__), 'palette')
    with open(os.path.join(palette_dir, 'style.css'), 'r', encoding='utf-8') as style_file:
        styles = style_file.read()
    with open(os.path.join(palette_dir, 'app.js'), 'r', encoding='utf-8') as script_file:
        script = script_file.read()

    html = """<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Simple Config Exporter</title>
    <style>
__VARIANT_EXPORTER_STYLES__
    </style>
  </head>
  <body>
    <main class="app">
      <section class="toolbar" aria-label="Config controls">
        <label class="field component-picker">
          <span>Component</span>
          <select id="componentSelect"></select>
        </label>
        <button id="addParameterButton" type="button">Add Parameter</button>
        <button id="addVariantButton" type="button">Add Config</button>
        <button id="refreshButton" type="button">Refresh</button>
        <button id="helpButton" type="button">Help</button>
      </section>

      <section class="table-shell" aria-label="Configs">
        <table id="variantTable">
          <thead id="tableHead"></thead>
          <tbody id="tableBody"></tbody>
        </table>
      </section>

      <section class="footer-controls">
        <label class="field mode-field">
          <span>Export Mode</span>
          <select id="exportModeSelect">
            <option value="step">STEP Files</option>
            <option value="fusion">Fusion Files (Read-Only)</option>
          </select>
        </label>
        <label class="field output-field" id="outputFolderField">
          <span>Output Folder</span>
          <input id="outputFolderInput" type="text">
        </label>
        <button id="chooseFolderButton" type="button">Choose</button>
        <button id="exportButton" type="button">Export STEP</button>
      </section>

      <div class="progress" id="progress">
        <div class="progress-bar" id="progressBar"></div>
      </div>
      <div id="status" role="status"></div>
      <section class="run-log" aria-label="Export log">
        <div class="run-log-title">Run Log</div>
        <div id="runLog"></div>
      </section>
      <div class="modal-overlay" id="parameterDialog" aria-hidden="true">
        <section class="modal" role="dialog" aria-modal="true" aria-labelledby="parameterDialogTitle">
          <div class="modal-header">
            <div id="parameterDialogTitle">Add Parameter</div>
            <button id="closeParameterDialogButton" class="remove" type="button">x</button>
          </div>
          <label class="field">
            <span>Parameter</span>
            <select id="parameterSelect"></select>
          </label>
          <div class="modal-actions">
            <button id="cancelParameterButton" type="button">Cancel</button>
            <button id="confirmParameterButton" type="button">Add Parameter</button>
          </div>
        </section>
      </div>
      <div class="modal-overlay" id="helpDialog" aria-hidden="true">
        <section class="modal help-modal" role="dialog" aria-modal="true" aria-labelledby="helpDialogTitle">
          <div class="modal-header">
            <div id="helpDialogTitle">Simple Config Exporter</div>
            <button id="closeHelpDialogButton" class="remove" type="button">x</button>
          </div>
          <div class="help-content">
            <h2>How it works</h2>
            <p>Choose a component, add user parameters, enter one row per config, then export each row.</p>
            <h2>STEP Files</h2>
            <p>Saves local .step files to the output folder you choose.</p>
            <h2>Fusion Files (Read-Only)</h2>
            <p>Requires the parent design to be saved to Fusion cloud. Saves each config to a variants folder beside the parent design, then marks each saved Fusion file read-only.</p>
            <p>Fusion may freeze or feel slow during this mode because each generated file must be saved, opened, marked read-only, and closed.</p>
            <h2>Notes</h2>
            <p>Original parameter values are restored after export. Only components with at least one body are shown. Fusion cloud search and folder results may take 5-10 minutes to update.</p>
          </div>
          <div class="modal-actions">
            <button id="dismissHelpButton" type="button">Close</button>
          </div>
        </section>
      </div>
    </main>
    <script>
__VARIANT_EXPORTER_SCRIPT__
    </script>
  </body>
</html>"""
    return (
        html
        .replace('__VARIANT_EXPORTER_STYLES__', styles)
        .replace('__VARIANT_EXPORTER_SCRIPT__', script)
    )


def send_initial_state():
    if not palette:
        return

    palette.sendInfoToHTML('initialState', json.dumps(current_palette_state()))


def current_palette_state():
    payload = {
        'parameters': current_user_parameters(),
        'components': current_components(),
        'outputFolder': last_output_folder,
        'document': current_document_state(),
    }
    return payload


def handle_palette_action(action, data):
    payload = _parse_json(data)

    if action == 'ready':
        send_initial_state()
        return {'ok': True, 'state': current_palette_state()}

    if action == 'refresh':
        set_last_output_folder(payload.get('outputFolder', ''))
        send_initial_state()
        return {'ok': True, 'state': current_palette_state()}

    if action == 'chooseOutputFolder':
        folder = choose_output_folder(payload.get('currentFolder', ''))
        set_last_output_folder(folder)
        return {'ok': True, 'folder': folder}

    if action == 'export':
        set_last_output_folder(payload.get('outputFolder', ''))
        exported = export_from_payload(payload)
        return {'ok': True, 'exported': exported}

    return {'ok': False, 'error': 'Unknown palette action: {0}'.format(action)}


def export_from_payload(payload):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise ValueError('Open a Fusion design before exporting configs.')

    component = component_from_token(payload.get('componentToken', ''))
    if not component:
        raise ValueError('Select a component before exporting.')
    parameter_names = payload.get('parameters') or []
    variants = payload.get('variants') or []
    output_folder = (payload.get('outputFolder') or '').strip()
    export_mode = payload.get('exportMode') or 'step'

    if not parameter_names:
        raise ValueError('Add at least one parameter column.')
    if not variants:
        raise ValueError('Add at least one config row.')
    if export_mode == 'step' and not output_folder:
        raise ValueError('Output folder is required.')
    if export_mode == 'fusion':
        assert_parent_saved(app)
    if export_mode not in ('step', 'fusion'):
        raise ValueError('Unknown export mode: {0}'.format(export_mode))

    rows = []
    for index, variant in enumerate(variants, start=1):
        name = (variant.get('name') or '').strip()
        values_by_parameter = variant.get('values') or {}

        if not name:
            raise ValueError('Config {0} name is required.'.format(index))

        values = []
        for parameter_name in parameter_names:
            value = (values_by_parameter.get(parameter_name) or '').strip()
            if not value:
                raise ValueError(
                    'Config {0} value is required for parameter {1}.'.format(index, parameter_name)
                )
            values.append(value)

        rows.append(VariantRow(name, values))

    if export_mode == 'fusion':
        return export_fusion_variants(design, component, parameter_names, rows, send_export_progress)

    os.makedirs(output_folder, exist_ok=True)
    return export_step_variants(design, component, parameter_names, rows, output_folder, send_export_progress)


def export_step_variants(design, component, parameter_names, rows, output_folder, progress_callback=None):
    if progress_callback:
        progress_callback(0, len(rows), 'Destination: {0}'.format(output_folder))

    def export_step(row, index, total):
        export_manager = design.exportManager
        filename = '{0} - {1}.step'.format(_safe_filename(component.name), _safe_filename(row.name))
        filepath = os.path.join(output_folder, filename)

        if progress_callback:
            progress_callback(index - 1, total, 'Exporting {0}'.format(row.name))

        options = export_manager.createSTEPExportOptions(filepath, component)
        if not export_manager.execute(options):
            raise RuntimeError('STEP export failed for variant: {0}'.format(row.name))

        if progress_callback:
            progress_callback(index, total, 'Saved STEP file: {0}'.format(filename))

        return filepath

    return export_variants(design, parameter_names, rows, export_step, progress_callback)


def export_fusion_variants(design, component, parameter_names, rows, progress_callback=None):
    app = adsk.core.Application.get()
    parent_document = app.activeDocument
    parent_data_file = assert_parent_saved(app)

    variants_folder = variants_data_folder(parent_data_file)
    if progress_callback:
        progress_callback(0, len(rows), 'Destination: {0}'.format(data_folder_path(variants_folder)))

    def save_fusion_copy(row, index, total):
        name = '{0} - {1}'.format(_safe_filename(component.name), _safe_filename(row.name))
        if progress_callback:
            progress_callback(index - 1, total, 'Exporting {0}'.format(row.name))

        future = component.saveCopyAs(
            name,
            variants_folder,
            'Generated by SimpleConfigExporter.',
            'fusion-config-exporter',
        )
        data_file = wait_for_data_file_future(future, 'Fusion cloud save failed for variant: {0}'.format(row.name))

        if progress_callback:
            progress_callback(index - 1, total, 'Saved Fusion file: {0}'.format(data_file.name))

        read_only = make_data_file_read_only(app, parent_document, data_file)
        if progress_callback:
            status = 'Marked read-only: {0}' if read_only else 'Could not confirm read-only status: {0}'
            progress_callback(index, total, status.format(data_file.name), '' if read_only else 'error')

        return {
            'name': data_file.name,
            'id': data_file.id,
            'folder': variants_folder.name,
            'readOnly': bool(read_only),
        }

    return export_variants(design, parameter_names, rows, save_fusion_copy, progress_callback)


def export_variants(design, parameter_names, rows, export_callback, progress_callback=None):
    user_parameters = design.userParameters
    parameters = []
    original_expressions = {}

    for name in parameter_names:
        parameter = user_parameters.itemByName(name)
        if not parameter:
            raise ValueError('User parameter not found: {0}'.format(name))
        parameters.append(parameter)
        original_expressions[name] = parameter.expression

    exported = []
    total = len(rows)
    app = adsk.core.Application.get()
    original_document = app.activeDocument if app else None

    try:
        for index, row in enumerate(rows, start=1):
            if len(row.values) != len(parameters):
                raise ValueError(
                    'Config {0} has {1} value(s), expected {2}.'.format(
                        row.name,
                        len(row.values),
                        len(parameters),
                    )
                )

            for parameter, value in zip(parameters, row.values):
                parameter.expression = value

            design.computeAll()
            adsk.doEvents()
            exported.append(export_callback(row, index, total))

            if original_document and original_document.isValid and not original_document.isActive:
                original_document.activate()
                adsk.doEvents()
    finally:
        if original_document and original_document.isValid and not original_document.isActive:
            original_document.activate()
            adsk.doEvents()

        for parameter in parameters:
            parameter.expression = original_expressions[parameter.name]
        design.computeAll()
        adsk.doEvents()

    return exported


def assert_parent_saved(app):
    document = app.activeDocument if app else None
    if not document or not document.isSaved or not document.dataFile:
        raise ValueError('Save the parent Fusion design before exporting Fusion files.')
    return document.dataFile


def variants_data_folder(parent_data_file):
    parent_folder = parent_data_file.parentFolder
    if not parent_folder:
        raise ValueError('The parent Fusion design does not have a cloud parent folder.')

    existing_folder = parent_folder.dataFolders.itemByName('variants')
    if existing_folder:
        return existing_folder

    folder = parent_folder.dataFolders.add('variants')
    if not folder:
        raise RuntimeError('Could not create Fusion cloud folder: variants')
    return folder


def data_folder_path(folder):
    names = []
    current = folder
    while current:
        names.append(current.name)
        current = current.parentFolder

    project_name = folder.parentProject.name if folder.parentProject else ''
    if project_name:
        names.append(project_name)

    names.reverse()
    return '/'.join(names)


def wait_for_data_file_future(future, error_message, timeout_seconds=300):
    if not future:
        raise RuntimeError(error_message)

    import time

    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        state = future.uploadState
        if state == adsk.core.UploadStates.UploadFinished:
            data_file = future.dataFile
            if data_file:
                return data_file
            raise RuntimeError(error_message)
        if state == adsk.core.UploadStates.UploadFailed:
            raise RuntimeError(error_message)
        adsk.doEvents()
        time.sleep(0.5)

    raise TimeoutError('{0} Timed out waiting for Fusion cloud upload.'.format(error_message))


def make_data_file_read_only(app, parent_document, data_file):
    ui = app.userInterface
    command_definition = ui.commandDefinitions.itemById('ActiveDocumentDeactivateCommand')
    if not command_definition:
        send_export_log('Could not find Fusion read-only command.', 'error')
        return False

    opened_document = None
    try:
        opened_document = app.documents.open(data_file, True)
        if not opened_document:
            send_export_log('Could not open saved Fusion file: {0}'.format(data_file.name), 'error')
            return False

        opened_document.activate()
        adsk.doEvents()

        if not command_definition.execute():
            send_export_log('Could not mark read-only: {0}'.format(data_file.name), 'error')
            return bool(opened_document.dataFile and opened_document.dataFile.isReadOnly)

        read_only = wait_for_read_only(opened_document)
        return read_only
    finally:
        if opened_document and opened_document.isValid:
            opened_document.close(False)
            adsk.doEvents()
        if parent_document and parent_document.isValid:
            parent_document.activate()
            adsk.doEvents()


def wait_for_read_only(document, timeout_seconds=30):
    import time

    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        data_file = document.dataFile if document and document.isValid else None
        if data_file and data_file.isReadOnly:
            return True
        adsk.doEvents()
        time.sleep(0.25)
    return False


def send_export_progress(current, total, message, level=''):
    send_export_event(current, total, message, level)


def send_export_log(message, level=''):
    send_export_event(None, None, message, level)


def send_export_event(current, total, message, level):
    if not palette:
        return

    payload = {'message': message, 'level': level}
    if current is not None:
        payload['current'] = current
    if total is not None:
        payload['total'] = total

    palette.sendInfoToHTML('exportProgress', json.dumps(payload))
    adsk.doEvents()


def current_user_parameters():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return []

    parameters = []
    user_parameters = design.userParameters
    for index in range(user_parameters.count):
        parameter = user_parameters.item(index)
        parameters.append({
            'name': parameter.name,
            'expression': parameter.expression,
        })
    return parameters


def current_document_state():
    app = adsk.core.Application.get()
    document = app.activeDocument if app else None
    data_file = document.dataFile if document and document.isSaved else None
    parent_folder = data_file.parentFolder if data_file else None

    return {
        'isSaved': bool(document and document.isSaved and data_file),
        'name': document.name if document else '',
        'folderName': parent_folder.name if parent_folder else '',
    }


def current_components():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return []

    components = []
    root_component = design.rootComponent
    if component_body_count(root_component) > 0:
        components.append({
            'token': 'root',
            'name': root_component.name,
            'path': root_component.name,
            'bodyCount': component_body_count(root_component),
        })

    all_occurrences = root_component.allOccurrences if root_component else None
    if all_occurrences:
        for index in range(all_occurrences.count):
            occurrence = all_occurrences.item(index)
            body_count = component_body_count(occurrence.component)
            if body_count < 1:
                continue
            components.append({
                'token': occurrence.entityToken,
                'name': occurrence.component.name,
                'path': occurrence.fullPathName,
                'bodyCount': body_count,
            })

    return components


def component_body_count(component):
    if not component or not component.bRepBodies:
        return 0
    return component.bRepBodies.count


def choose_output_folder(current_folder):
    app = adsk.core.Application.get()
    ui = app.userInterface

    folder_dialog = ui.createFolderDialog()
    folder_dialog.title = 'Choose STEP output folder'
    if current_folder:
        folder_dialog.initialDirectory = current_folder

    result = folder_dialog.showDialog()
    if result == adsk.core.DialogResults.DialogOK:
        return folder_dialog.folder
    return current_folder


def set_last_output_folder(folder):
    global last_output_folder

    if folder:
        last_output_folder = folder


def component_from_token(token):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return None

    if token == 'root':
        return design.rootComponent

    entities = design.findEntityByToken(token) if token else None
    if not entities:
        return None

    for entity in entities:
        occurrence = adsk.fusion.Occurrence.cast(entity)
        if occurrence and occurrence.component:
            return occurrence.component

    return None


def _parse_json(value):
    if not value:
        return {}
    return json.loads(value)


def _safe_filename(value):
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', '_', value.strip())
    safe = re.sub(r'\s+', ' ', safe)
    safe = safe.strip(' ._')
    return safe or 'variant'


def _toolbar_panel(ui):
    workspace = ui.workspaces.itemById(WORKSPACE_ID)
    if not workspace:
        return None

    for panel_id in PANEL_IDS:
        panel = workspace.toolbarPanels.itemById(panel_id)
        if panel:
            return panel
    return None


def _message(text):
    app = adsk.core.Application.get()
    if app and app.userInterface:
        app.userInterface.messageBox(text)
