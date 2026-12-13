-- JAZZ Maps: workaround for vanilla JA3 ModItemSector.lua bug (lines 388-391).
-- When creating a ModItemSector on an empty/Blocked sector and choosing an existing
-- vanilla map that is not present in the mod's overridden CampaignPreset.Sectors,
-- CopySatelliteSectorData() returns `copyFrom` early without calling CreateSatelliteSector(),
-- leaving self.SatelliteSectorObj == false (empty/uneditable in Mod Editor).

g_JAZZ_FixModItemSectorCopyWrapped = rawget(_G, "g_JAZZ_FixModItemSectorCopyWrapped") or false
g_JAZZ_FixModItemSectorCopyBase = rawget(_G, "g_JAZZ_FixModItemSectorCopyBase") or false

local function lFindFallbackSectorTemplate(copyFrom)
	if type(copyFrom) ~= "string" or copyFrom == "" then
		return nil
	end
	local origReplaced = rawget(_G, "OriginalSatSectorsReplaced")
	if type(origReplaced) == "table" then
		for _, sector in pairs(origReplaced) do
			if type(sector) == "table" and sector.Map == copyFrom then
				return sector
			end
		end
	end
	local campaigns = rawget(_G, "CampaignPresets")
	if type(campaigns) == "table" then
		for _, preset in pairs(campaigns) do
			local sectors = type(preset) == "table" and preset.Sectors
			if type(sectors) == "table" then
				for i = 1, #sectors do
					local sector = sectors[i]
					if type(sector) == "table" and sector.Map == copyFrom then
						return sector
					end
				end
			end
		end
	end
	return nil
end

local function lInstallModItemSectorCopyFix()
	if rawget(_G, "g_JAZZ_FixModItemSectorCopyWrapped") then
		return
	end
	local cls = rawget(_G, "ModItemSector")
	if type(cls) ~= "table" or type(cls.CopySatelliteSectorData) ~= "function" then
		return
	end

	local base = cls.CopySatelliteSectorData
	rawset(_G, "g_JAZZ_FixModItemSectorCopyBase", base)
	rawset(_G, "g_JAZZ_FixModItemSectorCopyWrapped", true)

	function cls:CopySatelliteSectorData(ged, copyFrom, ...)
		local mapName = g_JAZZ_FixModItemSectorCopyBase(self, ged, copyFrom, ...)
		if copyFrom and not self.SatelliteSectorObj and type(self.CreateSatelliteSector) == "function" then
			local template = lFindFallbackSectorTemplate(copyFrom)
			self:CreateSatelliteSector(template)
			if self.SatelliteSectorObj then
				self.SatelliteSectorObj.Id = self.sectorId
				if type(self.GetMapName) == "function" then
					self.SatelliteSectorObj.Map = self:GetMapName()
				end
			end
			local objModified = rawget(_G, "ObjModified")
			if type(objModified) == "function" then
				if ged and type(ged.ResolveObj) == "function" then
					local root = ged:ResolveObj("root")
					if root then
						objModified(root)
					end
				end
				objModified(self)
				if self.SatelliteSectorObj then
					objModified(self.SatelliteSectorObj)
				end
			end
		end
		return mapName
	end
end

lInstallModItemSectorCopyFix()

function OnMsg.ClassesBuilt()
	lInstallModItemSectorCopyFix()
end

function OnMsg.DataLoaded()
	lInstallModItemSectorCopyFix()
end

function OnMsg.ModsReloaded()
	lInstallModItemSectorCopyFix()
end
