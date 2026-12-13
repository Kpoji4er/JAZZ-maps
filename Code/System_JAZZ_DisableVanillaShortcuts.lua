-- JAZZ Maps: disable legacy vanilla SatelliteShortcutPreset entries (49 RiverStart* + 8 Subway*)
-- whose sector coordinates belong to the vanilla 20x12 map, not the JAZZ Maps 32x16 grid.
-- Future JAZZ-authored shortcuts (e.g. JAZZ_River_* / JAZZ_Subway_*) are unaffected.

g_JAZZ_DisableVanillaShortcutsWrapped = rawget(_G, "g_JAZZ_DisableVanillaShortcutsWrapped") or false
g_JAZZ_DisableVanillaShortcutsBase = rawget(_G, "g_JAZZ_DisableVanillaShortcutsBase") or false

local lLegacyVanillaSubwayIds = {
	SubwayB11toF12 = true,
	SubwayF12toG12 = true,
	SubwayF12toI11 = true,
	SubwayG14toG12 = true,
	SubwayJ14toG14 = true,
	SubwayK11toI11 = true,
	SubwayK11toK15 = true,
	SubwayK15toJ14 = true,
}

local function lIsLegacyVanillaShortcutId(id)
	if type(id) ~= "string" then
		return false
	end
	if string.sub(id, 1, 10) == "RiverStart" then
		return true
	end
	return lLegacyVanillaSubwayIds[id] == true
end

local function lDisableLegacyVanillaShortcuts()
	local shortcuts = rawget(_G, "SatelliteShortcuts")
	if type(shortcuts) == "table" then
		for id, preset in pairs(shortcuts) do
			if lIsLegacyVanillaShortcutId(id) and type(preset) == "table" then
				preset.disabled = true
			end
		end
	end

	local state = rawget(_G, "gv_SatelliteShortcutState")
	if type(state) == "table" then
		for id, data in pairs(state) do
			if lIsLegacyVanillaShortcutId(id) and type(data) == "table" then
				data.enabled = false
			end
		end
	end
end

local function lInstallShortcutDisableWrap()
	if rawget(_G, "g_JAZZ_DisableVanillaShortcutsWrapped") then
		return
	end
	local cls = rawget(_G, "SatelliteShortcutPreset")
	if type(cls) ~= "table" or type(cls.GetShortcutEnabled) ~= "function" then
		return
	end
	local base = cls.GetShortcutEnabled
	rawset(_G, "g_JAZZ_DisableVanillaShortcutsBase", base)
	rawset(_G, "g_JAZZ_DisableVanillaShortcutsWrapped", true)
	function cls:GetShortcutEnabled(...)
		if self and lIsLegacyVanillaShortcutId(self.id) then
			return false
		end
		return g_JAZZ_DisableVanillaShortcutsBase(self, ...)
	end
end

function OnMsg.ClassesBuilt()
	lInstallShortcutDisableWrap()
end

function OnMsg.DataLoaded()
	lInstallShortcutDisableWrap()
	lDisableLegacyVanillaShortcuts()
end

function OnMsg.ModsReloaded()
	lInstallShortcutDisableWrap()
	lDisableLegacyVanillaShortcuts()
end

function OnMsg.NewGame()
	lInstallShortcutDisableWrap()
	lDisableLegacyVanillaShortcuts()
end

function OnMsg.LoadGame()
	lInstallShortcutDisableWrap()
	lDisableLegacyVanillaShortcuts()
end

function OnMsg.OpenSatelliteView()
	lDisableLegacyVanillaShortcuts()
end
