-- JAZZ Maps: 3.0 U-Bahn underground SatelliteShortcutPreset network + ClearCollapse redirect.
-- Vanilla Subway* shortcuts pointed to 20x12 sectors and are disabled by System_JAZZ_DisableVanillaShortcuts.lua.
-- These 8 JAZZ_Subway_* shortcuts mirror the exact vanilla ring topology on the 32x16 JAZZ Maps grid:
--   A24_Underground (Station A, adj. A25_Underground Diesel Klinik)
--     <-> J22_Underground (Station B, ClearCollapse)
--         <-> I22_Underground (Secret Tunnel, surface I22)
--             <-> P15_Underground (Lab K11U)
--                 <-> L16_Underground (Station D, adj. L17_Underground Fort Brigand)
--                     <-> J15_Underground (Lab J14U)
--                         <-> J28_Underground (Station C)
--                             <-> O23_Underground (Lab G12U)
--                                 <-> J22_Underground (Station B)

g_JAZZ_SubwayShortcutsRegistered = rawget(_G, "g_JAZZ_SubwayShortcutsRegistered") or false
g_JAZZ_ClearCollapseWrapInstalled = rawget(_G, "g_JAZZ_ClearCollapseWrapInstalled") or false
g_JAZZ_ClearCollapseBaseExec = rawget(_G, "g_JAZZ_ClearCollapseBaseExec") or false

local lSubwaySpecs = {
	{
		id = "JAZZ_Subway_A24_J22",
		start_sector = "A24_Underground",
		end_sector = "J22_Underground",
		g1 = "A24",
		g2 = "J22",
		entry_direction_start = "South",
		entry_direction_end = "North",
		travel_time = 6,
	},
	{
		id = "JAZZ_Subway_J22_O23",
		start_sector = "J22_Underground",
		end_sector = "O23_Underground",
		g1 = "J22",
		g2 = "O23",
		entry_direction_start = "South",
		entry_direction_end = "North",
		travel_time = 3,
	},
	{
		id = "JAZZ_Subway_J22_I22",
		start_sector = "J22_Underground",
		end_sector = "I22_Underground",
		g1 = "J22",
		g2 = "I22",
		entry_direction_start = "South",
		entry_direction_end = "North",
		travel_time = 2,
	},
	{
		id = "JAZZ_Subway_J28_O23",
		start_sector = "J28_Underground",
		end_sector = "O23_Underground",
		g1 = "J28",
		g2 = "O23",
		entry_direction_start = "West",
		entry_direction_end = "East",
		travel_time = 4,
	},
	{
		id = "JAZZ_Subway_J15_J28",
		start_sector = "J15_Underground",
		end_sector = "J28_Underground",
		g1 = "J15",
		g2 = "J28",
		entry_direction_start = "North",
		entry_direction_end = "South",
		travel_time = 6,
	},
	{
		id = "JAZZ_Subway_P15_I22",
		start_sector = "P15_Underground",
		end_sector = "I22_Underground",
		g1 = "P15",
		g2 = "I22",
		entry_direction_start = "North",
		entry_direction_end = "South",
		travel_time = 5,
	},
	{
		id = "JAZZ_Subway_P15_L16",
		start_sector = "P15_Underground",
		end_sector = "L16_Underground",
		g1 = "P15",
		g2 = "L16",
		entry_direction_start = "East",
		entry_direction_end = "West",
		travel_time = 3,
	},
	{
		id = "JAZZ_Subway_L16_J15",
		start_sector = "L16_Underground",
		end_sector = "J15_Underground",
		g1 = "L16",
		g2 = "J15",
		entry_direction_start = "North",
		entry_direction_end = "East",
		travel_time = 2,
	},
}

local function lRegisterJazzSubwayShortcuts()
	if not rawget(_G, "SatelliteShortcutPreset") then
		return
	end
	local shortcuts = rawget(_G, "SatelliteShortcuts")
	for _, spec in ipairs(lSubwaySpecs) do
		if not (type(shortcuts) == "table" and shortcuts[spec.id]) then
			local g1, g2 = spec.g1, spec.g2
			local preset = PlaceObj("SatelliteShortcutPreset", {
				id = spec.id,
				group = "Underground",
				start_sector = spec.start_sector,
				end_sector = spec.end_sector,
				shortcut_direction_entrance_sector = spec.end_sector,
				shortcut_direction_exit_sector = spec.start_sector,
				entry_direction_start = spec.entry_direction_start,
				entry_direction_end = spec.entry_direction_end,
				VisibilitySectors = {
					spec.start_sector,
					spec.end_sector,
				},
				TravelTimeInSectors = spec.travel_time,
				disabled = true,
				speed_const = "UBahnDefault",
				terrain = "Shortcut_UBahn",
				GetPath = function(self)
					local secs = rawget(_G, "gv_Sectors")
					local s1 = secs and secs[g1]
					local s2 = secs and secs[g2]
					if not (s1 and s2 and s1.XMapPosition and s2.XMapPosition) then
						return empty_table
					end
					return {
						s1.XMapPosition,
						s2.XMapPosition,
					}
				end,
			})
			if preset and type(preset.Register) == "function" then
				preset:Register()
			end
			shortcuts = rawget(_G, "SatelliteShortcuts")
		end
	end
	rawset(_G, "g_JAZZ_SubwayShortcutsRegistered", true)
end

local function lInstallClearCollapseRedirect()
	if rawget(_G, "g_JAZZ_ClearCollapseWrapInstalled") then
		return
	end
	local cls = rawget(_G, "SectorEnableCustomOperation")
	if type(cls) ~= "table" or type(cls.__exec) ~= "function" then
		return
	end
	rawset(_G, "g_JAZZ_ClearCollapseBaseExec", cls.__exec)
	rawset(_G, "g_JAZZ_ClearCollapseWrapInstalled", true)
	function cls:__exec(obj, context, ...)
		local origSector = self.sector_id
		if self.operation == "UBahn_ClearCollapse" and origSector == "F12_Underground" then
			local secs = rawget(_G, "gv_Sectors")
			if secs and secs["J22_Underground"] then
				self.sector_id = "J22_Underground"
				local ok, r1, r2 = pcall(g_JAZZ_ClearCollapseBaseExec, self, obj, context, ...)
				self.sector_id = origSector
				if not ok then
					error(r1)
				end
				return r1, r2
			end
		end
		return g_JAZZ_ClearCollapseBaseExec(self, obj, context, ...)
	end
end

function OnMsg.ClassesBuilt()
	lRegisterJazzSubwayShortcuts()
	lInstallClearCollapseRedirect()
end

function OnMsg.DataLoaded()
	lRegisterJazzSubwayShortcuts()
	lInstallClearCollapseRedirect()
end

function OnMsg.ModsReloaded()
	lRegisterJazzSubwayShortcuts()
	lInstallClearCollapseRedirect()
end

function OnMsg.NewGame()
	lRegisterJazzSubwayShortcuts()
	lInstallClearCollapseRedirect()
end

function OnMsg.LoadGame()
	lRegisterJazzSubwayShortcuts()
	lInstallClearCollapseRedirect()
end
