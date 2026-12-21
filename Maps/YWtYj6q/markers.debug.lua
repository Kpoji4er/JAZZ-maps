{
	{
		Groups = false,
		LootTableIds = {
			"SmallContainer_Exceptional",
		},
		handle = 61997056,
		map = "YWtYj6q",
		name = 'InventoryItemSpawn#056 "КОНТЕЙНЕР"',
		path = "InventoryItemSpawn ",
		type = "InventoryItemSpawn",
	},
	{
		Groups = false,
		LootTableIds = {
			"SmallContainer",
		},
		handle = 81543168,
		map = "YWtYj6q",
		name = 'InventoryItemSpawn#168 "Сумка"',
		path = "InventoryItemSpawn ",
		type = "InventoryItemSpawn",
	},
	{
		Groups = false,
		LootTableIds = {
			"Jazz_Random_Ammo_Drop_T1",
		},
		handle = 906444800,
		map = "YWtYj6q",
		name = 'IntelInventoryItemSpawn#800 "Сумка"',
		path = "IntelInventoryItemSpawn ",
		type = "IntelInventoryItemSpawn",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1090935123,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#123 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1229756560,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#560 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Legion_Hostage_Killer",
		},
		handle = 1276043211,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#211 (Legion_Hostage_Killer)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5",
		},
		handle = 1283063845,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#845 Legion_Sergant_Camp5 (Rebels_Squad_LegionCamp5)",
		path = "UnitMarker Legion_Sergant_Camp5",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1437379995,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#995 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1522565141,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#141 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1603737242,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#242 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1641307361,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#361 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		BanterTriggerEffects = {
			PlaceObj('BanterHasPlayed', {
				Banters = {
					"RebelHostage",
				},
			}),
		},
		Groups = {
			"Rebel_Hostage",
		},
		SpecificBanters = {
			"RebelHostage",
		},
		handle = 1685323577,
		items = {
			{
				editor_view_abridged = "If any of banter(s) played: RebelHostage",
				filter_type = "banter",
				reference_id = "RebelHostage",
				type = "BanterHasPlayed",
			},
		},
		map = "YWtYj6q",
		name = "UnitMarker#577 Rebel_Hostage_Unit (Rebel_Hostage)",
		path = "UnitMarker Rebel_Hostage_Unit",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Legion_Hostage_Killer",
		},
		handle = 1760644359,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#359 (Legion_Hostage_Killer)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"Rebels_Squad_LegionCamp5_2",
		},
		handle = 1871315875,
		items = {},
		map = "YWtYj6q",
		name = "UnitMarker#875 (Rebels_Squad_LegionCamp5_2)",
		path = "UnitMarker ",
		type = "UnitMarker",
	},
	{
		Groups = {
			"BarrySeal_Recruit",
		},
		handle = 2107001001,
		items = {
			{
				editor_view_abridged = "if not BarryJoined and SuppliesDelivered",
				filter_type = "quest",
				reference_id = "RebelsSavior",
				type = "QuestIsVariableBool",
				var = set({
	BarryJoined = false,
	SuppliesDelivered = true,
}),
			},
			{
				editor_view_abridged = "if BarryJoined",
				filter_type = "quest",
				reference_id = "RebelsSavior",
				type = "QuestIsVariableBool",
				var = set( "BarryJoined" ),
			},
		},
		map = "YWtYj6q",
		name = "UnitMarker#001 BarrySeal_Recruit (BarrySeal_Recruit)",
		path = "UnitMarker BarrySeal_Recruit",
		type = "UnitMarker",
	},
}