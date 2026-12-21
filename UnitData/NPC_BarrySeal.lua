UndefineClass('NPC_BarrySeal')
DefineClass.NPC_BarrySeal = {
	__parents = { "UnitData" },
	__generated_by_class = "ModItemUnitDataCompositeDef",


	comment = "Бывший контрабандист (NPC для найма в K5)",
	object_class = "UnitData",
	Portrait = "Mod/Dv3mFVN/MercPortraits/BarrySeal.png",
	BigPortrait = "Mod/Dv3mFVN/MercPortraits/BarrySeal_Big.png",
	Name = T(890000000013010, --[[ModItemUnitDataCompositeDef NPC_BarrySeal Name]] "Берриман Сил"),
	Affiliation = "Other",
	immortal = true,
	ImportantNPC = true,
	AppearancesList = {
		PlaceObj('AppearanceWeight', {
			'Preset', "ForeignMerc_01",
			'Weight', 100,
		}),
	},
	gender = "Male",
}
