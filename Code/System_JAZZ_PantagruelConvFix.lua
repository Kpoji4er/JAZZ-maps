-- JAZZ Maps: remap vanilla Pantagruel conversation sector checks to 32x16 grid.
-- Vanilla Chimurenga_1 requires PlayerIsInSectors { "D8" } (vanilla Pantagruel Downtown);
-- in JAZZ Maps Pantagruel Downtown is "E16". Patching the condition in-place avoids
-- duplicating the entire 3200-line vanilla conversation and works on existing saves.

local function lPatchConversationSectors(conv_id, from_sector, to_sector)
	local convs = rawget(_G, "Conversations")
	local conv = type(convs) == "table" and convs[conv_id]
	if not conv or type(conv.Conditions) ~= "table" then
		return
	end
	for _, cond in ipairs(conv.Conditions) do
		if IsKindOf(cond, "PlayerIsInSectors") and type(cond.Sectors) == "table" then
			for i, sec in ipairs(cond.Sectors) do
				if sec == from_sector then
					cond.Sectors[i] = to_sector
				end
			end
		end
	end
end

local function lApplyPantagruelConvFixes()
	lPatchConversationSectors("Chimurenga_1", "D8", "E16")
end

function OnMsg.DataLoaded()
	lApplyPantagruelConvFixes()
end

function OnMsg.ModsReloaded()
	lApplyPantagruelConvFixes()
end

function OnMsg.NewGame()
	lApplyPantagruelConvFixes()
end

function OnMsg.LoadGame()
	lApplyPantagruelConvFixes()
end
