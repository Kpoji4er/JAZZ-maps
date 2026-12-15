-- JAZZ Maps: fix "Missing text" on sector/savegame loading screens.
-- Root cause in vanilla JA3:
--   1. _Savegame.lua saves metadata.mapName = TGetID(sector.display_name)
--   2. XZuluLoadingScreen.lua reads T{TranslationTable[metadata.mapName]} (and quest notes via TranslationTable[tid])
--   3. Custom/modded sectors without a ModItemLocTable entry have T(tid, "text") as a Lua table,
--      which works in-game via T[2] fallback, but TranslationTable[tid] is nil -> "Missing text" on load!
--   4. Older saves created on previously unnamed sectors have metadata.mapName == false or stale tid.
--
-- This script:
--   [A] Populates TranslationTable[tid] for all custom T(tid, str) sector display_names & quest texts
--       (never overwriting existing valid engine/localization entries).
--   [B] Wraps GetLoadingScreenParamsFromMetadata so old/broken savegame metadata falls back to
--       the current sector's display_name in CampaignPresets instead of showing "Missing text".

g_JAZZ_LoadingScreenLocWrapInstalled = rawget(_G, "g_JAZZ_LoadingScreenLocWrapInstalled") or false
g_JAZZ_LoadingScreenLocBase = rawget(_G, "g_JAZZ_LoadingScreenLocBase") or false

local function lRegisterTInTranslationTable(tval)
	if type(tval) ~= "table" then
		return nil
	end
	local tid = tval[1]
	local raw = tval[2]
	if type(tid) ~= "number" or type(raw) ~= "string" or raw == "" then
		return nil
	end
	local tt = rawget(_G, "TranslationTable")
	if type(tt) == "table" and not tt[tid] then
		tt[tid] = raw
	end
	return tid
end

local function lPopulateJazzTranslationTable()
	local tt = rawget(_G, "TranslationTable")
	if type(tt) ~= "table" then
		return
	end

	-- 1. All sectors in CampaignPresets (available even in Main Menu before loading a save!)
	local campaigns = rawget(_G, "CampaignPresets")
	if type(campaigns) == "table" then
		for _, preset in pairs(campaigns) do
			local sectors = type(preset) == "table" and preset.Sectors
			if type(sectors) == "table" then
				for i = 1, #sectors do
					local sec = sectors[i]
					if type(sec) == "table" and sec.display_name then
						lRegisterTInTranslationTable(sec.display_name)
					end
				end
			end
		end
	end

	-- 2. Live gv_Sectors (if a campaign is currently loaded)
	local liveSectors = rawget(_G, "gv_Sectors")
	if type(liveSectors) == "table" then
		for _, sec in pairs(liveSectors) do
			if type(sec) == "table" and sec.display_name then
				lRegisterTInTranslationTable(sec.display_name)
			end
		end
	end

	-- 3. Custom Quests DisplayName & NoteDefs.Text (also looked up via TranslationTable on loading screen)
	local quests = rawget(_G, "Quests")
	if type(quests) == "table" then
		for _, q in pairs(quests) do
			if type(q) == "table" then
				if q.DisplayName then
					lRegisterTInTranslationTable(q.DisplayName)
				end
				if type(q.NoteDefs) == "table" then
					for i = 1, #q.NoteDefs do
						local note = q.NoteDefs[i]
						if type(note) == "table" and note.Text then
							lRegisterTInTranslationTable(note.Text)
						end
					end
				end
			end
		end
	end
end

local function lResolveSectorDisplayNameTid(campaignId, sectorId)
	if type(sectorId) ~= "string" or sectorId == "" then
		return nil
	end
	local tt = rawget(_G, "TranslationTable")
	local liveSectors = rawget(_G, "gv_Sectors")
	local sec = type(liveSectors) == "table" and liveSectors[sectorId]
	if not sec then
		local campaigns = rawget(_G, "CampaignPresets")
		local preset = type(campaigns) == "table" and (campaigns[campaignId or "HotDiamonds"] or campaigns.HotDiamonds)
		local sectors = type(preset) == "table" and preset.Sectors
		if type(sectors) == "table" then
			for i = 1, #sectors do
				if type(sectors[i]) == "table" and sectors[i].Id == sectorId then
					sec = sectors[i]
					break
				end
			end
		end
	end
	if type(sec) == "table" and sec.display_name then
		lRegisterTInTranslationTable(sec.display_name)
		local tid = TGetID(sec.display_name)
		if tid and type(tt) == "table" and tt[tid] then
			return tid
		end
	end
	return nil
end

local function lInstallLoadingScreenLocWrap()
	if rawget(_G, "g_JAZZ_LoadingScreenLocWrapInstalled") then
		return
	end
	local base = rawget(_G, "GetLoadingScreenParamsFromMetadata")
	if type(base) ~= "function" then
		return
	end
	rawset(_G, "g_JAZZ_LoadingScreenLocBase", base)
	rawset(_G, "g_JAZZ_LoadingScreenLocWrapInstalled", true)
	function GetLoadingScreenParamsFromMetadata(metadata, reason)
		lPopulateJazzTranslationTable()
		if type(metadata) == "table" and metadata.sector then
			local tt = rawget(_G, "TranslationTable")
			local curTid = metadata.mapName
			if not (curTid and type(tt) == "table" and tt[curTid]) then
				local fixedTid = lResolveSectorDisplayNameTid(metadata.campaign, metadata.sector)
				if fixedTid then
					metadata.mapName = fixedTid
				end
			end
		end
		return g_JAZZ_LoadingScreenLocBase(metadata, reason)
	end
end

function OnMsg.ClassesBuilt()
	lInstallLoadingScreenLocWrap()
	lPopulateJazzTranslationTable()
end

function OnMsg.DataLoaded()
	lInstallLoadingScreenLocWrap()
	lPopulateJazzTranslationTable()
end

function OnMsg.ModsReloaded()
	lInstallLoadingScreenLocWrap()
	lPopulateJazzTranslationTable()
end

function OnMsg.NewGame()
	lInstallLoadingScreenLocWrap()
	lPopulateJazzTranslationTable()
end

function OnMsg.LoadGame()
	lInstallLoadingScreenLocWrap()
	lPopulateJazzTranslationTable()
end
