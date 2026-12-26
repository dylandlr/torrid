// Written by Tools/armoury/gunsound/build.py table from GunEvents.json. Do not edit: retime a clip there and run it again.
static const FCue LacquerFire[]={
    {0.0000,"LacquerFire_ampoule_spends","fill_n",EGroup::Mech,4},
    {0.0000,"LacquerFire_muzzle_blast","muzzle",EGroup::Shot,6},
    {0.0000,"LacquerFire_muzzle_tail","muzzle",EGroup::Tail,3},
    {0.0000,"LacquerFire_pulse","frame",EGroup::Mech,3},
    {0.0000,"LacquerFire_slide_back","slide",EGroup::Mech,4},
    {0.0010,"LacquerFire_reeds_ring","reed_top",EGroup::Tail,3},
    {0.0120,"LacquerFire_drum_refills","frame",EGroup::Mech,3},
    {0.0340,"LacquerFire_slide_home","slide",EGroup::Mech,4},
    {0.1900,"LacquerFire_trigger_resets","trigger",EGroup::Mech,4},
    {0.2500,"LacquerFire_striker_cocks","striker",EGroup::Mech,4},
};
static const FCue LacquerDry[]={
    {0.0000,"LacquerDry_trigger_pulled","trigger",EGroup::Mech,2},
    {0.0500,"LacquerDry_striker_falls","striker",EGroup::Mech,3},
    {0.2600,"LacquerDry_striker_cocks","striker",EGroup::Mech,3},
};
static const FCue LacquerReload[]={
    {-0.2500,"LacquerReload_hand_sets_off","clip",EGroup::Work,2},
    {0.0400,"LacquerReload_latch_opens","clip",EGroup::Work,3},
    {0.1300,"LacquerReload_hand_takes_rail","clip",EGroup::Work,2},
    {0.1500,"LacquerReload_rail_draws_clear","clip",EGroup::Work,2},
    {0.4000,"LacquerReload_old_rail_away","clip",EGroup::Work,2},
    {1.0000,"LacquerReload_new_rail_up","clip",EGroup::Work,2},
    {1.1000,"LacquerReload_rail_slides_in","clip",EGroup::Work,2},
    {1.4600,"LacquerReload_hand_lets_go","clip",EGroup::Work,2},
    {1.5500,"LacquerReload_latch_shuts","clip",EGroup::Work,3},
    {1.5500,"LacquerReload_reeds_wake","reed_top",EGroup::Work,2},
    {1.5500,"LacquerReload_seams_light","frame",EGroup::Work,2},
    {1.5800,"LacquerReload_gun_returns","frame",EGroup::Work,2},
};
static const FCue LacquerEquip[]={
    {0.0000,"LacquerEquip_gun_rises","frame",EGroup::Work,2},
    {0.3000,"LacquerEquip_reeds_wake","reed_top",EGroup::Work,2},
    {0.3000,"LacquerEquip_seams_light","frame",EGroup::Work,2},
    {0.3000,"LacquerEquip_striker_cocks","striker",EGroup::Work,2},
};
static const FCue LacquerHolster[]={
    {0.0000,"LacquerHolster_gun_drops","frame",EGroup::Work,2},
};
static const FCue CapstanFire[]={
    {0.0000,"CapstanFire_medium_surges","medium",EGroup::Mech,5},
    {0.0000,"CapstanFire_muzzle_blast","muzzle",EGroup::Shot,5},
    {0.0000,"CapstanFire_muzzle_tail","muzzle",EGroup::Tail,3},
    {0.0000,"CapstanFire_ram_back","pump",EGroup::Mech,4},
    {0.0000,"CapstanFire_wheel_spins","wheel",EGroup::Mech,3},
    {0.0080,"CapstanFire_boiler_refills","frame",EGroup::Mech,3},
    {0.0110,"CapstanFire_barrels_turn","barrels",EGroup::Mech,5},
    {0.0260,"CapstanFire_capsule_drops","hopper",EGroup::Mech,5},
    {0.0472,"CapstanFire_barrels_lock","barrels",EGroup::Mech,5},
    {0.1060,"CapstanFire_capsule_seats","feed",EGroup::Mech,5},
    {0.1100,"CapstanFire_ram_home","pump",EGroup::Mech,4},
    {0.1160,"CapstanFire_trigger_resets","trigger",EGroup::Mech,4},
    {0.1260,"CapstanFire_pawl_resets","ram",EGroup::Mech,4},
};
static const FCue CapstanDry[]={
    {0.0000,"CapstanDry_trigger_pulled","trigger",EGroup::Mech,2},
    {0.0340,"CapstanDry_ram_knocks","pump",EGroup::Mech,3},
    {0.1300,"CapstanDry_ram_home","pump",EGroup::Mech,3},
    {0.2000,"CapstanDry_trigger_resets","trigger",EGroup::Mech,3},
};
static const FCue CapstanReload[]={
    {-0.2500,"CapstanReload_hand_sets_off","hopper",EGroup::Work,2},
    {0.0400,"CapstanReload_hand_takes_hopper","hopper",EGroup::Work,2},
    {0.0800,"CapstanReload_relief_opens","relief",EGroup::Work,2},
    {0.1200,"CapstanReload_lever_out","lever",EGroup::Work,2},
    {0.1600,"CapstanReload_hopper_unlocks","hopper",EGroup::Work,2},
    {0.3400,"CapstanReload_hopper_lifts","hopper",EGroup::Work,2},
    {0.4200,"CapstanReload_lever_stops","lever",EGroup::Work,2},
    {1.0200,"CapstanReload_new_hopper_up","hopper",EGroup::Work,2},
    {1.5200,"CapstanReload_hopper_sets_down","hopper",EGroup::Work,2},
    {1.7000,"CapstanReload_hopper_twists","hopper",EGroup::Work,2},
    {1.7200,"CapstanReload_medium_fills","medium",EGroup::Work,2},
    {1.7200,"CapstanReload_relief_shuts","relief",EGroup::Work,2},
    {1.8400,"CapstanReload_hopper_locks","hopper",EGroup::Work,2},
    {1.8600,"CapstanReload_hand_lets_go","hopper",EGroup::Work,2},
    {1.8600,"CapstanReload_lever_winds","lever",EGroup::Work,2},
    {1.9000,"CapstanReload_gun_returns","frame",EGroup::Work,2},
    {1.9000,"CapstanReload_pressure_up","frame",EGroup::Work,2},
    {2.1200,"CapstanReload_lever_home","lever",EGroup::Work,2},
};
static const FCue CapstanEquip[]={
    {0.0000,"CapstanEquip_gun_rises","frame",EGroup::Work,2},
    {0.1600,"CapstanEquip_barrels_spin_up","barrels",EGroup::Work,2},
    {0.5500,"CapstanEquip_barrels_lock","barrels",EGroup::Work,2},
};
static const FCue CapstanHolster[]={
    {0.0000,"CapstanHolster_gun_drops","frame",EGroup::Work,2},
};
