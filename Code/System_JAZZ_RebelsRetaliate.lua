-- JAZZ Maps: post-combat neutral transition for allied Rebels + betrayal consequences.
--
-- Why:
--   In JA3 (Weapon.lua:AttackReaction), `neutral_retaliate = true` only triggers
--   for units on sides "neutral" or "enemyNeutral". Allied Rebels placed with
--   Side = "ally" across Ernie/mainland maps (M1, M2, M4, M5, L1, K4, K5, I2, D15)
--   stay "ally" after combat ends and never turn hostile when attacked by the player.
--
-- Behavior (Variant 1 - post-combat only, applied to all allied Rebels):
--   1. When combat & sector conflict are over and no non-Rebel enemies remain on map,
--      switch all living allied Rebels (`Affiliation == "Rebel"` and `neutral_retaliate`)
--      from "ally" to "neutral" so vanilla `neutral_retaliate` works normally.
--      Also strip `immortal` while neutral (recording original state) so a one-shot
--      player kill works instead of reviving them into Unconscious.
--   2. If a new conflict with non-Rebel enemies starts in a sector where the player
--      has NOT betrayed the Rebels, restore neutral Rebels back to "ally" (and restore
--      original `immortal`) so they fight alongside the player again.
--   3. When the player attacks neutral Rebels:
--      - Strip `immortal` permanently for Rebels on the current map.
--      - Ensure all remaining neutral Rebels on the map also turn "enemy1" right after
--        vanilla AttackReaction finishes (so allies behind cover don't stay neutral).
--      - If Rebel_NPC_Ghost is present/attacked (or in M4), fail `JAZZ_REBELS_1_SeizeTheOutlook`
--        if not already completed/failed.
--      - On Ernie island (or when Ghost is attacked), apply a one-time loyalty penalty
--        to both `Rebels_Ernie` and `ErnieVillage`.

GameVar("gv_JAZZ_RebelImmortalSaved", function() return {} end)
GameVar("gv_JAZZ_RebelBetrayedSectors", function() return {} end)
GameVar("gv_JAZZ_RebelLoyaltyPenaltyApplied", function() return {} end)

local REBEL_LOYALTY_PENALTY = -25
local ERNIE_LOYALTY_PENALTY = -15

local ERNIE_ISLAND_SECTORS = {
	I2 = true, I3 = true, I4 = true, I5 = true, I6 = true, I7 = true,
	J2 = true, J3 = true, J4 = true, J5 = true, J6 = true, J7 = true,
	K2 = true, K3 = true, K4 = true, K5 = true, K6 = true, K7 = true,
	L1 = true, L2 = true, L3 = true, L4 = true, L5 = true, L6 = true, L7 = true,
	M1 = true, M2 = true, M3 = true, M4 = true, M5 = true, M6 = true,
}

local function lEnsureGameVars()
	if type(gv_JAZZ_RebelImmortalSaved) ~= "table" then
		gv_JAZZ_RebelImmortalSaved = {}
	end
	if type(gv_JAZZ_RebelBetrayedSectors) ~= "table" then
		gv_JAZZ_RebelBetrayedSectors = {}
	end
	if type(gv_JAZZ_RebelLoyaltyPenaltyApplied) ~= "table" then
		gv_JAZZ_RebelLoyaltyPenaltyApplied = {}
	end
end

local function lIsRebelUnit(unit)
	return IsValid(unit)
		and not unit:IsDead()
		and unit.Affiliation == "Rebel"
		and not not unit.neutral_retaliate
end

local function lIsGhostUnit(unit)
	return IsValid(unit) and unit.unitdatadef_id == "Rebel_NPC_Ghost"
end

local function lIsErnieIslandSector(sector_id)
	if not sector_id then return false end
	if ERNIE_ISLAND_SECTORS[sector_id] then return true end
	local sector = gv_Sectors and gv_Sectors[sector_id]
	if not sector then return false end
	return sector.Label1 == "Ernie"
		or sector.WeatherZone == "Erny"
		or sector.City == "ErnieVillage"
		or sector.City == "Rebels_Ernie"
end

local function lHasNonRebelEnemies()
	for _, unit in ipairs(g_Units or empty_table) do
		if IsValid(unit) and not unit:IsDead() and unit.team then
			local side = unit.team.side
			if (side == "enemy1" or side == "enemy2") and unit.Affiliation ~= "Rebel" then
				return true
			end
		end
	end
	return false
end

local function lHasHostileRebels()
	for _, unit in ipairs(g_Units or empty_table) do
		if IsValid(unit) and not unit:IsDead() and unit.team and unit.Affiliation == "Rebel" then
			local side = unit.team.side
			if side == "enemy1" or side == "enemy2" then
				return true
			end
		end
	end
	return false
end

local function lIsUnitDefImmortal(unit)
	local defs = rawget(_G, "UnitDataDefs")
	local def = defs and unit and unit.unitdatadef_id and defs[unit.unitdatadef_id]
	return not not (def and def.immortal)
end

local function lSwitchRebelsToNeutralIfSafe()
	if g_Combat or not g_Units then return end
	local sector_id = gv_CurrentSectorId
	local sector = sector_id and gv_Sectors and gv_Sectors[sector_id]
	if sector and sector.conflict then return end
	if lHasNonRebelEnemies() then return end

	lEnsureGameVars()

	local changed = false
	for _, unit in ipairs(g_Units) do
		if lIsRebelUnit(unit) and unit.team and unit.team.side == "ally" then
			unit:SetSide("neutral")
			if unit.immortal then
				if unit.session_id then
					gv_JAZZ_RebelImmortalSaved[unit.session_id] = true
				end
				unit.immortal = false
			end
			changed = true
		end
	end

	if changed and type(InvalidateDiplomacy) == "function" then
		InvalidateDiplomacy()
	end
end

local function lRestoreRebelsToAllyForConflict()
	if not g_Units then return end
	local sector_id = gv_CurrentSectorId
	lEnsureGameVars()
	if sector_id and gv_JAZZ_RebelBetrayedSectors[sector_id] then return end
	if lHasHostileRebels() then return end
	if not lHasNonRebelEnemies() then return end

	local changed = false
	for _, unit in ipairs(g_Units) do
		if lIsRebelUnit(unit) and unit.team and unit.team.side == "neutral" then
			unit:SetSide("ally")
			if unit.session_id and gv_JAZZ_RebelImmortalSaved[unit.session_id] and lIsUnitDefImmortal(unit) then
				unit.immortal = true
			end
			changed = true
		end
	end

	if changed and type(InvalidateDiplomacy) == "function" then
		InvalidateDiplomacy()
	end
end

local function lScheduleNeutralSync()
	if type(CreateGameTimeThread) == "function" then
		CreateGameTimeThread(function()
			Sleep(1)
			lSwitchRebelsToNeutralIfSafe()
		end)
	else
		lSwitchRebelsToNeutralIfSafe()
	end
end

local function lCollectAttackedNeutralRebels(target, results)
	local hit_rebels = {}
	local seen = {}

	local function addIfNeutralRebel(obj)
		if not IsKindOf(obj, "Unit") or seen[obj] then return end
		if obj.Affiliation ~= "Rebel" or not obj.neutral_retaliate then return end
		local side = obj.team and obj.team.side
		if side ~= "neutral" and side ~= "enemyNeutral" then return end
		seen[obj] = true
		hit_rebels[#hit_rebels + 1] = obj
	end

	-- Direct target (even on miss, matching Weapon.lua:AttackReaction)
	if IsKindOf(target, "Unit") then
		addIfNeutralRebel(target)
	end

	if type(results) == "table" and not results.no_damage then
		local hits = (#results > 0) and results or results.area_hits
		if type(hits) == "table" then
			for _, hit in ipairs(hits) do
				if type(hit) == "table" and IsKindOf(hit.obj, "Unit") then
					local direct = not hit.obj.stray or hit.obj.aoe or hit.aoe
					if direct then
						addIfNeutralRebel(hit.obj)
					end
				end
			end
		end
	end

	return hit_rebels
end

local function lApplyRebelBetrayalConsequences(sector_id, ghost_involved)
	lEnsureGameVars()

	if sector_id then
		gv_JAZZ_RebelBetrayedSectors[sector_id] = true
	end

	-- Fail M4 Outlook quest if Ghost was attacked / present during betrayal and quest is not completed
	if (ghost_involved or sector_id == "M4") and type(QuestGetState) == "function" and type(SetQuestVar) == "function" then
		local quest = QuestGetState("JAZZ_REBELS_1_SeizeTheOutlook")
		if quest and not quest.Completed and not quest.Failed then
			SetQuestVar(quest, "Failed", true)
		end
	end

	-- Apply loyalty loss in Ernie Village and Ernie Rebels (once per sector incident)
	local penalty_key = sector_id or "_global"
	if (ghost_involved or lIsErnieIslandSector(sector_id)) and not gv_JAZZ_RebelLoyaltyPenaltyApplied[penalty_key] then
		gv_JAZZ_RebelLoyaltyPenaltyApplied[penalty_key] = true
		if type(CityModifyLoyalty) == "function" then
			local reason = T(890000000009901, "Нападение на повстанцев")
			CityModifyLoyalty("Rebels_Ernie", REBEL_LOYALTY_PENALTY, reason)
			CityModifyLoyalty("ErnieVillage", ERNIE_LOYALTY_PENALTY, reason)
		end
	end
end

local function lEnrageRemainingNeutralRebels()
	if not g_Units then return end
	local changed = false
	for _, unit in ipairs(g_Units) do
		if lIsRebelUnit(unit) and unit.team then
			local side = unit.team.side
			if side == "neutral" or side == "enemyNeutral" then
				unit.immortal = false
				if unit.session_id and type(gv_JAZZ_RebelImmortalSaved) == "table" then
					gv_JAZZ_RebelImmortalSaved[unit.session_id] = nil
				end
				unit:SetSide("enemy1")
				changed = true
			end
		end
	end
	if changed and type(InvalidateDiplomacy) == "function" then
		InvalidateDiplomacy()
	end
end

function OnMsg.OnAttack(attacker, action, target, results, attack_args)
	if not IsKindOf(attacker, "Unit") or not (attacker.team and attacker.team.player_team) then
		return
	end

	local hit_rebels = lCollectAttackedNeutralRebels(target, results)
	if #hit_rebels == 0 then
		return
	end

	lEnsureGameVars()

	local ghost_involved = false
	for _, unit in ipairs(hit_rebels) do
		if lIsGhostUnit(unit) then
			ghost_involved = true
		end
		unit.immortal = false
		if unit.session_id then
			gv_JAZZ_RebelImmortalSaved[unit.session_id] = nil
		end
	end

	-- Also strip immortal from any other Rebel on the map (e.g. Ghost if his guard was attacked)
	for _, unit in ipairs(g_Units or empty_table) do
		if IsValid(unit) and unit.Affiliation == "Rebel" then
			if lIsGhostUnit(unit) and not unit:IsDead() then
				ghost_involved = true
			end
			if unit.immortal then
				unit.immortal = false
			end
			if unit.session_id then
				gv_JAZZ_RebelImmortalSaved[unit.session_id] = nil
			end
		end
	end

	lApplyRebelBetrayalConsequences(gv_CurrentSectorId, ghost_involved)

	-- Let vanilla AttackReaction handle the attacked unit(s) & combat start first,
	-- then turn any out-of-sight neutral Rebels on the map hostile as well.
	if type(CreateGameTimeThread) == "function" then
		CreateGameTimeThread(function()
			Sleep(1)
			lEnrageRemainingNeutralRebels()
		end)
	end
end

function OnMsg.CombatEnd()
	lSwitchRebelsToNeutralIfSafe()
	lScheduleNeutralSync()
end

function OnMsg.CombatEndAfterAwarenessReset()
	lSwitchRebelsToNeutralIfSafe()
end

function OnMsg.ConflictEnd()
	lSwitchRebelsToNeutralIfSafe()
	lScheduleNeutralSync()
end

function OnMsg.ExplorationStart()
	lSwitchRebelsToNeutralIfSafe()
end

function OnMsg.EnterSector()
	if lHasNonRebelEnemies() then
		lRestoreRebelsToAllyForConflict()
	else
		lScheduleNeutralSync()
	end
end

function OnMsg.LoadGame()
	lScheduleNeutralSync()
end

function OnMsg.ConversationEnded()
	lScheduleNeutralSync()
end

function OnMsg.CombatStarting()
	lRestoreRebelsToAllyForConflict()
end
