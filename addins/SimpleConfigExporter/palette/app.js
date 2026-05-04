const state = {
  components: [],
  selectedComponentToken: '',
  availableParameters: [],
  selectedParameters: [],
  variants: [{ name: 'variant_001', values: {} }],
  outputFolder: '',
  exportMode: 'step',
  documentState: {
    isSaved: false,
    name: '',
    folderName: '',
  },
};

const componentSelect = document.getElementById('componentSelect');
const parameterSelect = document.getElementById('parameterSelect');
const addParameterButton = document.getElementById('addParameterButton');
const addVariantButton = document.getElementById('addVariantButton');
const refreshButton = document.getElementById('refreshButton');
const tableHead = document.getElementById('tableHead');
const tableBody = document.getElementById('tableBody');
const exportModeSelect = document.getElementById('exportModeSelect');
const outputFolderField = document.getElementById('outputFolderField');
const outputFolderInput = document.getElementById('outputFolderInput');
const chooseFolderButton = document.getElementById('chooseFolderButton');
const exportButton = document.getElementById('exportButton');
const progressElement = document.getElementById('progress');
const progressBarElement = document.getElementById('progressBar');
const statusElement = document.getElementById('status');
const runLogElement = document.getElementById('runLog');
const parameterDialog = document.getElementById('parameterDialog');
const closeParameterDialogButton = document.getElementById('closeParameterDialogButton');
const cancelParameterButton = document.getElementById('cancelParameterButton');
const confirmParameterButton = document.getElementById('confirmParameterButton');
const helpButton = document.getElementById('helpButton');
const helpDialog = document.getElementById('helpDialog');
const closeHelpDialogButton = document.getElementById('closeHelpDialogButton');
const dismissHelpButton = document.getElementById('dismissHelpButton');

window.fusionJavaScriptHandler = {
  handle(action, data) {
    try {
      if (action === 'initialState') {
        applyInitialState(JSON.parse(data || '{}'));
      } else if (action === 'exportProgress') {
        updateProgress(JSON.parse(data || '{}'));
      }
      return 'OK';
    } catch (error) {
      setStatus(error.message, 'error');
      return 'FAILED';
    }
  },
};

document.addEventListener('DOMContentLoaded', async () => {
  componentSelect.addEventListener('change', () => {
    state.selectedComponentToken = componentSelect.value;
    updateActionStates();
  });
  addParameterButton.addEventListener('click', openParameterDialog);
  helpButton.addEventListener('click', openHelpDialog);
  closeHelpDialogButton.addEventListener('click', closeHelpDialog);
  dismissHelpButton.addEventListener('click', closeHelpDialog);
  helpDialog.addEventListener('click', (event) => {
    if (event.target === helpDialog) {
      closeHelpDialog();
    }
  });
  closeParameterDialogButton.addEventListener('click', closeParameterDialog);
  cancelParameterButton.addEventListener('click', closeParameterDialog);
  confirmParameterButton.addEventListener('click', addSelectedParameter);
  parameterDialog.addEventListener('click', (event) => {
    if (event.target === parameterDialog) {
      closeParameterDialog();
    }
  });
  addVariantButton.addEventListener('click', addVariant);
  refreshButton.addEventListener('click', refreshParameters);
  chooseFolderButton.addEventListener('click', chooseOutputFolder);
  exportButton.addEventListener('click', exportVariants);
  exportModeSelect.addEventListener('change', () => {
    state.exportMode = exportModeSelect.value;
    render();
  });
  outputFolderInput.addEventListener('input', () => {
    state.outputFolder = outputFolderInput.value;
    updateActionStates();
  });

  render();
  setStatus('Waiting for Fusion bridge...', '');
  const response = await sendToFusion('ready', {});
  applyResponseState(response);
  if (response && response.ok) {
    setStatus(`Loaded ${state.availableParameters.length} parameter(s).`, '');
  } else {
    setStatus((response && response.error) || 'Could not load Fusion data.', 'error');
  }
});

function applyInitialState(payload) {
  state.components = payload.components || [];
  state.availableParameters = payload.parameters || [];
  state.outputFolder = payload.outputFolder || state.outputFolder;
  state.documentState = payload.document || state.documentState;
  outputFolderInput.value = state.outputFolder;

  const componentTokens = new Set(state.components.map((component) => component.token));
  if (!componentTokens.has(state.selectedComponentToken)) {
    state.selectedComponentToken = state.components.length ? state.components[0].token : '';
  }

  const availableNames = new Set(state.availableParameters.map((parameter) => parameter.name));
  state.selectedParameters = state.selectedParameters.filter((name) => availableNames.has(name));

  for (const variant of state.variants) {
    for (const parameterName of Object.keys(variant.values)) {
      if (!availableNames.has(parameterName)) {
        delete variant.values[parameterName];
      }
    }
  }

  render();
}

function addSelectedParameter() {
  const parameterName = parameterSelect.value;
  if (!parameterName || state.selectedParameters.includes(parameterName)) {
    renderParameterSelect();
    return;
  }

  state.selectedParameters.push(parameterName);
  const expression = parameterExpression(parameterName);
  for (const variant of state.variants) {
    variant.values[parameterName] = expression;
  }

  render();
  setStatus(`Added parameter ${parameterName}.`, '');
  closeParameterDialog();
}

function openParameterDialog() {
  renderParameterSelect();
  if (!parameterSelect.value) {
    setStatus('No more parameters are available to add.', 'error');
    updateActionStates();
    return;
  }

  parameterDialog.classList.add('visible');
  parameterDialog.setAttribute('aria-hidden', 'false');
  parameterSelect.focus();
}

function closeParameterDialog() {
  parameterDialog.classList.remove('visible');
  parameterDialog.setAttribute('aria-hidden', 'true');
}

function openHelpDialog() {
  helpDialog.classList.add('visible');
  helpDialog.setAttribute('aria-hidden', 'false');
  dismissHelpButton.focus();
}

function closeHelpDialog() {
  helpDialog.classList.remove('visible');
  helpDialog.setAttribute('aria-hidden', 'true');
}

function removeParameter(parameterName) {
  state.selectedParameters = state.selectedParameters.filter((name) => name !== parameterName);
  for (const variant of state.variants) {
    delete variant.values[parameterName];
  }
  render();
}

function addVariant() {
  const variantNumber = state.variants.length + 1;
  const variant = {
    name: `variant_${String(variantNumber).padStart(3, '0')}`,
    values: {},
  };

  for (const parameterName of state.selectedParameters) {
    variant.values[parameterName] = parameterExpression(parameterName);
  }

  state.variants.push(variant);
  render();
}

function removeVariant(index) {
  if (state.variants.length <= 1) {
    return;
  }
  state.variants.splice(index, 1);
  render();
}

async function refreshParameters() {
  const response = await sendToFusion('refresh', {
    outputFolder: outputFolderInput.value,
  });
  applyResponseState(response);
  setStatus(
    response && response.ok ? `Loaded ${state.availableParameters.length} parameter(s).` : response.error,
    response && response.ok ? '' : 'error'
  );
}

async function chooseOutputFolder() {
  const response = await sendToFusion('chooseOutputFolder', {
    currentFolder: outputFolderInput.value,
  });

  if (response && response.ok && response.folder) {
    state.outputFolder = response.folder;
    outputFolderInput.value = response.folder;
  } else if (response && !response.ok) {
    setStatus(response.error || 'Could not choose output folder.', 'error');
  }
}

async function exportVariants() {
  const validationError = exportValidationError();
  if (validationError) {
    setStatus(validationError, 'error');
    updateActionStates();
    return;
  }

  const component = selectedComponent();
  const modeLabel = exportModeLabel();
  const destinationLine = state.exportMode === 'fusion'
    ? 'Cloud folder: parent folder / variants'
    : `Output folder: ${outputFolderInput.value.trim()}`;
  const confirmed = window.confirm(
    [
      `Export ${state.variants.length} ${modeLabel}?`,
      '',
      `Component: ${component ? component.path || component.name : ''}`,
      `Parameters: ${state.selectedParameters.join(', ')}`,
      destinationLine,
    ].join('\n')
  );
  if (!confirmed) {
    setStatus('Export cancelled.', '');
    return;
  }

  clearRunLog();
  addRunLog(startLogMessage());
  setExportControlsEnabled(false);
  updateProgress({
    current: 0,
    total: state.variants.length,
    message: '',
  });

  const response = await sendToFusion('export', {
    exportMode: state.exportMode,
    componentToken: state.selectedComponentToken,
    parameters: state.selectedParameters,
    variants: state.variants,
    outputFolder: outputFolderInput.value,
  });

  if (response && response.ok) {
    if (Array.isArray(response.exported)) {
      updateProgress({
        current: response.exported.length,
        total: response.exported.length,
        message: '',
      });
      setStatus(exportSuccessMessage(response.exported), 'success');
      addRunLog(exportSuccessMessage(response.exported), 'success');
      addFusionCloudDelayNote();
    } else {
      setStatus('Export request sent.', 'success');
      addRunLog('Export request sent.', 'success');
    }
  } else {
    setStatus((response && response.error) || 'Export failed.', 'error');
    addRunLog((response && response.error) || 'Export failed.', 'error');
  }
  setExportControlsEnabled(true);
  updateActionStates();
}

function render() {
  renderComponentSelect();
  renderParameterSelect();
  renderTable();
  renderExportMode();
  updateActionStates();
}

function applyResponseState(response) {
  if (response && response.state) {
    applyInitialState(response.state);
  }
}

function renderComponentSelect() {
  const selected = state.selectedComponentToken || componentSelect.value;
  componentSelect.innerHTML = '';

  for (const component of state.components) {
    const option = document.createElement('option');
    option.value = component.token;
    option.textContent = component.path || component.name;
    componentSelect.appendChild(option);
  }

  if (selected) {
    componentSelect.value = selected;
  }
  state.selectedComponentToken = componentSelect.value;
}

function renderParameterSelect() {
  const selected = parameterSelect.value;
  parameterSelect.innerHTML = '';
  let selectedStillAvailable = false;

  for (const parameter of state.availableParameters) {
    if (state.selectedParameters.includes(parameter.name)) {
      continue;
    }

    const option = document.createElement('option');
    option.value = parameter.name;
    option.textContent = `${parameter.name} (${parameter.expression})`;
    parameterSelect.appendChild(option);
    if (parameter.name === selected) {
      selectedStillAvailable = true;
    }
  }

  if (selectedStillAvailable) {
    parameterSelect.value = selected;
  } else if (parameterSelect.options.length > 0) {
    parameterSelect.selectedIndex = 0;
  }

  addParameterButton.disabled = !parameterSelect.value;
  confirmParameterButton.disabled = !parameterSelect.value;
}

function renderTable() {
  tableHead.innerHTML = '';
  tableBody.innerHTML = '';

  const headerRow = document.createElement('tr');
  headerRow.appendChild(headerCell('Config', 'variant-name'));

  for (const parameterName of state.selectedParameters) {
    const th = headerCell('', 'parameter-column');
    const wrapper = document.createElement('div');
    wrapper.className = 'parameter-heading';

    const label = document.createElement('span');
    label.textContent = parameterName;

    const removeButton = document.createElement('button');
    removeButton.type = 'button';
    removeButton.className = 'remove';
    removeButton.textContent = 'x';
    removeButton.addEventListener('click', () => removeParameter(parameterName));

    wrapper.append(label, removeButton);
    th.appendChild(wrapper);
    headerRow.appendChild(th);
  }

  const actionsHeader = headerCell('', '');
  actionsHeader.style.width = '42px';
  headerRow.appendChild(actionsHeader);
  tableHead.appendChild(headerRow);

  state.variants.forEach((variant, rowIndex) => {
    const row = document.createElement('tr');

    const nameCell = document.createElement('td');
    nameCell.className = 'variant-name';
    nameCell.appendChild(textInput(variant.name, {
      onInput: (value) => {
        variant.name = value;
        updateActionStates();
      },
    }));
    row.appendChild(nameCell);

    for (const parameterName of state.selectedParameters) {
      const valueCell = document.createElement('td');
      valueCell.className = 'parameter-column';
      valueCell.appendChild(textInput(variant.values[parameterName] || parameterExpression(parameterName), {
        onInput: (value) => {
          variant.values[parameterName] = value;
          updateActionStates();
        },
      }));
      row.appendChild(valueCell);
    }

    const actionCell = document.createElement('td');
    const removeButton = document.createElement('button');
    removeButton.type = 'button';
    removeButton.className = 'remove';
    removeButton.textContent = 'x';
    removeButton.disabled = state.variants.length <= 1;
    removeButton.addEventListener('click', () => removeVariant(rowIndex));
    actionCell.appendChild(removeButton);
    row.appendChild(actionCell);

    tableBody.appendChild(row);
  });
}

function headerCell(text, className) {
  const th = document.createElement('th');
  th.textContent = text;
  if (className) {
    th.className = className;
  }
  return th;
}

function textInput(value, options) {
  const input = document.createElement('input');
  input.type = 'text';
  input.value = value || '';
  if (options && options.onInput) {
    input.addEventListener('input', () => options.onInput(input.value));
  }
  return input;
}

function parameterExpression(parameterName) {
  const parameter = state.availableParameters.find((item) => item.name === parameterName);
  return parameter ? parameter.expression : '';
}

function setStatus(message, type) {
  statusElement.textContent = message || '';
  statusElement.className = type || '';
}

function exportValidationError() {
  if (!state.selectedComponentToken) {
    return 'Select a component.';
  }
  if (state.selectedParameters.length === 0) {
    return 'Add at least one parameter.';
  }
  if (!state.variants.length) {
    return 'Add at least one config.';
  }
  if (state.exportMode === 'step' && !outputFolderInput.value.trim()) {
    return 'Choose an output folder.';
  }
  if (state.exportMode === 'fusion' && !(state.documentState && state.documentState.isSaved)) {
    return 'Save the parent Fusion design before exporting Fusion files.';
  }

  for (let rowIndex = 0; rowIndex < state.variants.length; rowIndex += 1) {
    const variant = state.variants[rowIndex];
    if (!String(variant.name || '').trim()) {
      return `Config ${rowIndex + 1} needs a name.`;
    }

    for (const parameterName of state.selectedParameters) {
      if (!String(variant.values[parameterName] || '').trim()) {
        return `Config ${rowIndex + 1} needs a value for ${parameterName}.`;
      }
    }
  }

  return '';
}

function selectedComponent() {
  return state.components.find((component) => component.token === state.selectedComponentToken);
}

function updateActionStates() {
  setExportButtonState(!exportValidationError());
  addParameterButton.disabled = !parameterSelect.value;
}

function renderExportMode() {
  exportModeSelect.value = state.exportMode;
  const isStepMode = state.exportMode === 'step';
  outputFolderField.classList.toggle('is-hidden', !isStepMode);
  chooseFolderButton.classList.toggle('is-hidden', !isStepMode);
  exportButton.textContent = isStepMode ? 'Export STEP' : 'Save Fusion Files';
}

function updateProgress(progress) {
  const total = Number(progress.total || 0);
  const current = Number(progress.current || 0);
  const percent = total > 0 ? Math.max(0, Math.min(100, Math.round((current / total) * 100))) : 0;
  progressElement.style.display = total > 1 ? 'block' : 'none';
  progressBarElement.style.width = `${percent}%`;
  setStatus(progress.message || '', '');
  addRunLog(progress.message || '', progress.level || '');
}

function setExportControlsEnabled(isEnabled) {
  setExportButtonState(isEnabled && !exportValidationError());
  addParameterButton.disabled = !isEnabled || !parameterSelect.value;
  addVariantButton.disabled = !isEnabled;
  refreshButton.disabled = !isEnabled;
  helpButton.disabled = !isEnabled;
  chooseFolderButton.disabled = !isEnabled;
  componentSelect.disabled = !isEnabled;
  parameterSelect.disabled = !isEnabled;
  exportModeSelect.disabled = !isEnabled;
  outputFolderInput.disabled = !isEnabled;
  confirmParameterButton.disabled = !isEnabled || !parameterSelect.value;
}

function setExportButtonState(isEnabled) {
  const validationError = exportValidationError();
  const enabled = Boolean(isEnabled && !validationError);
  exportButton.disabled = !enabled;
  exportButton.classList.toggle('is-disabled', !enabled);
  exportButton.setAttribute('aria-disabled', String(!enabled));
  exportButton.title = enabled ? exportButtonTitle() : validationError;
}

function exportModeLabel() {
  return state.exportMode === 'fusion' ? 'Fusion file(s), marked read-only' : 'STEP file(s)';
}

function exportButtonTitle() {
  return state.exportMode === 'fusion'
    ? 'Save Fusion files to a cloud variants folder'
    : 'Export STEP files';
}

function exportSuccessMessage(exported) {
  if (state.exportMode !== 'fusion') {
    return `Done: saved ${exported.length} STEP file(s).`;
  }

  const readOnlyCount = exported.filter((item) => item && item.readOnly).length;
  if (readOnlyCount === exported.length) {
    return `Done: saved ${exported.length} Fusion file(s) to variants; ${readOnlyCount} marked read-only.`;
  }
  return `Done with warnings: saved ${exported.length} Fusion file(s) to variants; ${readOnlyCount} marked read-only.`;
}

function addFusionCloudDelayNote() {
  if (state.exportMode !== 'fusion') {
    return;
  }
  addRunLog('Fusion cloud may take 5-10 minutes to update search and folder results.');
}

function startLogMessage() {
  return state.exportMode === 'fusion'
    ? `Started Fusion Files export: ${state.variants.length} config(s)`
    : `Started STEP export: ${state.variants.length} config(s)`;
}

function clearRunLog() {
  runLogElement.innerHTML = '';
  runLogElement.parentElement.classList.add('visible');
}

function addRunLog(message, type) {
  if (!message) {
    return;
  }

  const lastItem = runLogElement.lastElementChild;
  if (lastItem && lastItem.textContent.endsWith(message)) {
    return;
  }

  const item = document.createElement('div');
  const timestamp = new Date().toLocaleTimeString();
  item.textContent = `${timestamp} ${message}`;
  item.className = type ? `run-log-line ${type}` : 'run-log-line';
  runLogElement.appendChild(item);
  runLogElement.parentElement.classList.add('visible');
  runLogElement.parentElement.scrollTop = runLogElement.parentElement.scrollHeight;
}

async function sendToFusion(action, payload) {
  const bridge = await waitForFusionBridge();
  if (!bridge) {
    console.log('Fusion bridge unavailable', action, payload);
    return { ok: false, error: 'Fusion bridge is unavailable.' };
  }

  const rawResponse = bridge.fusionSendData(action, JSON.stringify(payload || {}));
  const resolvedResponse = rawResponse && typeof rawResponse.then === 'function'
    ? await rawResponse
    : rawResponse;

  if (!resolvedResponse) {
    return { ok: true };
  }

  try {
    return JSON.parse(resolvedResponse);
  } catch (error) {
    return { ok: false, error: resolvedResponse };
  }
}

async function waitForFusionBridge() {
  const deadline = Date.now() + 10000;
  while (Date.now() < deadline) {
    if (window.adsk && window.adsk.fusionSendData) {
      return window.adsk;
    }
    await delay(100);
  }
  return null;
}

function delay(milliseconds) {
  return new Promise((resolve) => {
    setTimeout(resolve, milliseconds);
  });
}
