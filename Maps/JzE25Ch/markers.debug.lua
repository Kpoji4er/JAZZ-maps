{
	{
		Groups = false,
		LootTableIds = {
			"IntelSecretStash",
		},
		handle = 837009408,
		map = "JzE25Ch",
		name = 'IntelInventoryItemSpawn#408 "SECRET STASH"',
		path = "IntelInventoryItemSpawn ",
		type = "IntelInventoryItemSpawn",
	},
	{
		Groups = false,
		handle = 1019191630,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#630",
		path = "Position ",
		type = "Position",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1034707790,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#790 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		BanterTriggerEffects = {
			PlaceObj('PlayBanterEffect', {
				Banters = {
					"CharonsBoat_Shipwreck02_Infected",
				},
				banterSequentialWaitFor = "BanterStart",
				searchInMap = true,
				searchInMarker = false,
			}),
		},
		Groups = false,
		handle = 1045368849,
		items = {
			{
				editor_view_abridged = "Shipwreck_Infected = true",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableBool",
				var = "Shipwreck_Infected",
			},
			{
				editor_view_abridged = "Quest CharonsBoat:ShipwreckClues =  100% from (ShipwreckClues + 1)",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableNum",
				var = "ShipwreckClues",
			},
			{
				editor_view_abridged = "Play banter(s): CharonsBoat_Shipwreck02_Infected",
				filter_type = "banter",
				reference_id = "CharonsBoat_Shipwreck02_Infected",
				type = "PlayBanterEffect",
			},
		},
		map = "JzE25Ch",
		name = 'CustomInteractable#849 "Examine"',
		path = "CustomInteractable ",
		type = "CustomInteractable",
	},
	{
		Groups = false,
		handle = 1073050573,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#573",
		path = "Position ",
		type = "Position",
	},
	{
		BanterTriggerEffects = {
			PlaceObj('PlayBanterEffect', {
				Banters = {
					"CharonsBoat_Shipwreck03_Crew",
				},
				banterSequentialWaitFor = "BanterStart",
				searchInMap = true,
				searchInMarker = false,
			}),
		},
		Groups = false,
		handle = 1098114503,
		items = {
			{
				editor_view_abridged = "Shipwreck_Crew = true",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableBool",
				var = "Shipwreck_Crew",
			},
			{
				editor_view_abridged = "Quest CharonsBoat:ShipwreckClues =  100% from (ShipwreckClues + 1)",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableNum",
				var = "ShipwreckClues",
			},
			{
				editor_view_abridged = "Play banter(s): CharonsBoat_Shipwreck03_Crew",
				filter_type = "banter",
				reference_id = "CharonsBoat_Shipwreck03_Crew",
				type = "PlayBanterEffect",
			},
		},
		map = "JzE25Ch",
		name = 'CustomInteractable#503 "Examine"',
		path = "CustomInteractable ",
		type = "CustomInteractable",
	},
	{
		Groups = false,
		handle = 1126492553,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#553",
		path = "Position ",
		type = "Position",
	},
	{
		BanterTriggerEffects = {
			PlaceObj('PlayBanterEffect', {
				Banters = {
					"CharonsBoat_Shipwreck01_DeadBodies",
				},
				banterSequentialWaitFor = "BanterStart",
				searchInMap = true,
				searchInMarker = false,
			}),
		},
		Groups = false,
		handle = 1226372890,
		items = {
			{
				editor_view_abridged = "Shipwreck_DeadBodies = true",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableBool",
				var = "Shipwreck_DeadBodies",
			},
			{
				editor_view_abridged = "Quest CharonsBoat:ShipwreckClues =  100% from (ShipwreckClues + 1)",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableNum",
				var = "ShipwreckClues",
			},
			{
				editor_view_abridged = "Play banter(s): CharonsBoat_Shipwreck01_DeadBodies",
				filter_type = "banter",
				reference_id = "CharonsBoat_Shipwreck01_DeadBodies",
				type = "PlayBanterEffect",
			},
		},
		map = "JzE25Ch",
		name = 'CustomInteractable#890 "Examine"',
		path = "CustomInteractable ",
		type = "CustomInteractable",
	},
	{
		Groups = false,
		handle = 1236723523,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#523",
		path = "Position ",
		type = "Position",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1280225643,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#643 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		BanterTriggerEffects = {
			PlaceObj('PlayBanterEffect', {
				Banters = {
					"CharonsBoat_Shipwreck04_Mound",
				},
				banterSequentialWaitFor = "BanterStart",
				searchInMap = true,
				searchInMarker = false,
			}),
		},
		Groups = false,
		handle = 1379920403,
		items = {
			{
				editor_view_abridged = "Shipwreck_Mound = true",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableBool",
				var = "Shipwreck_Mound",
			},
			{
				editor_view_abridged = "Quest CharonsBoat:ShipwreckClues =  100% from (ShipwreckClues + 1)",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestSetVariableNum",
				var = "ShipwreckClues",
			},
			{
				editor_view_abridged = "Play banter(s): CharonsBoat_Shipwreck04_Mound",
				filter_type = "banter",
				reference_id = "CharonsBoat_Shipwreck04_Mound",
				type = "PlayBanterEffect",
			},
		},
		map = "JzE25Ch",
		name = 'CustomInteractable#403 "Examine"',
		path = "CustomInteractable ",
		type = "CustomInteractable",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1463465532,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#532 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1520855009,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#009 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = false,
		handle = 1526774615,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#615",
		path = "Position ",
		type = "Position",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1569861065,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#065 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"ShipInfected",
		},
		handle = 1618566831,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "UnitMarker#831 (ShipInfected)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = false,
		handle = 1638108616,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#616",
		path = "Position ",
		type = "Position",
	},
	{
		Groups = false,
		handle = 1791831197,
		items = {
			{
				editor_view_abridged = "if Shipwreck_OperationCompleted",
				filter_type = "quest",
				reference_id = "CharonsBoat",
				type = "QuestIsVariableBool",
				var = set( "Shipwreck_OperationCompleted" ),
			},
		},
		map = "JzE25Ch",
		name = "Position#197",
		path = "Position ",
		type = "Position",
	},
}