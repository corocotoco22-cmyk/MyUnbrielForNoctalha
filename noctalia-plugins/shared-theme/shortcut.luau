--!nonstrict
-- Botão do Control Center (Super+S): tema compartilhado com os apps.
--
-- "Ligado" garante que os templates de sistema do Noctalia estejam ativos:
--   qt, kcolorscheme, gtk3, gtk4
-- e reaplica a paleta atual nesses apps. "Desligado" remove esses templates
-- (os undo hooks do Noctalia restauram o visual anterior dos apps), mantendo
-- os demais templates (umbriel, btop, ...) como estiverem.
--
-- Clique com o botão direito abre Settings -> Templates para escolher
-- templates individualmente.

local SHARED = { "qt", "kcolorscheme", "gtk3", "gtk4" }

local busy = false

local function currentIds()
  local raw = noctalia.getSetting("theme.templates.builtin_ids")
  local ids = {}
  if type(raw) == "table" then
    for _, id in ipairs(raw) do
      ids[#ids + 1] = tostring(id)
    end
  end
  return ids
end

local function includes(list, wanted)
  for _, item in ipairs(list) do
    if item == wanted then
      return true
    end
  end
  return false
end

local function builtinTemplatesEnabled()
  return noctalia.getSetting("theme.templates.enable_builtin_templates") ~= false
end

local function isEnabled(ids)
  if not builtinTemplatesEnabled() then
    return false
  end
  for _, id in ipairs(SHARED) do
    if not includes(ids, id) then
      return false
    end
  end
  return true
end

local function tomlIds(ids)
  local parts = {}
  for _, id in ipairs(ids) do
    parts[#parts + 1] = '"' .. tostring(id):gsub("\\", "\\\\"):gsub('"', '\\"') .. '"'
  end
  return "[ " .. table.concat(parts, ", ") .. " ]"
end

local enabled = isEnabled(currentIds())

local function render()
  shortcut.setLabel("Tema apps")
  shortcut.setIcon("palette")
  shortcut.setActive(enabled)
  shortcut.setEnabled(not busy)
end

render()

-- O Noctalia chama isto quando o valor lido por getSetting muda (GUI, TUI, etc.).
function onConfigChanged()
  if busy then
    return
  end
  enabled = isEnabled(currentIds())
  render()
end

local function notifyError(detail)
  noctalia.notifyError(
    "Tema compartilhado",
    detail ~= nil and detail ~= "" and detail or "não consegui aplicar o tema nos apps"
  )
end

local function finish(ok, action)
  busy = false
  enabled = isEnabled(currentIds())
  if ok then
    noctalia.notify(
      "Tema compartilhado",
      action == "on" and "Apps Qt/KDE/GTK usando o tema do Noctalia."
        or "Apps Qt/KDE/GTK voltaram ao tema próprio."
    )
  end
  render()
end

local function runMsg(args, onDone)
  local argv = { "noctalia", "msg" }
  for _, arg in ipairs(args) do
    argv[#argv + 1] = arg
  end

  if not noctalia.runAsync(argv, function(result)
    if result.exitCode ~= 0 then
      onDone(false, result.stderr ~= "" and result.stderr or result.stdout)
      return
    end
    onDone(true, "")
  end) then
    onDone(false, "noctalia não está em execução")
  end
end

function onClick()
  if busy then
    return
  end

  local ids = currentIds()
  local turningOn = not isEnabled(ids)
  local target = {}

  for _, id in ipairs(ids) do
    local drop = false
    if not turningOn then
      for _, shared in ipairs(SHARED) do
        if id == shared then
          drop = true
          break
        end
      end
    end
    if not drop then
      target[#target + 1] = id
    end
  end

  if turningOn then
    for _, shared in ipairs(SHARED) do
      if not includes(target, shared) then
        target[#target + 1] = shared
      end
    end
  end

  busy = true
  render()

  local steps = {
    { "config-set", "theme.templates.builtin_ids", tomlIds(target) },
  }
  if turningOn and not builtinTemplatesEnabled() then
    steps[#steps + 1] = { "config-set", "theme.templates.enable_builtin_templates", "true" }
  end
  steps[#steps + 1] = { "templates-apply" }

  local index = 1
  local function nextStep()
    if index > #steps then
      finish(true, turningOn and "on" or "off")
      return
    end
    local step = steps[index]
    index = index + 1
    runMsg(step, function(ok, detail)
      if not ok then
        notifyError(detail)
        finish(false)
        return
      end
      nextStep()
    end)
  end

  nextStep()
end

function onRightClick()
  noctalia.runAsync({ "noctalia", "msg", "settings-open", "templates" })
end

-- Permite alternar por IPC (útil para scripts e para testar):
--   noctalia msg plugin ian/shared-theme:shortcut all toggle
function onIpc(event)
  if event == "toggle" then
    onClick()
  end
end
