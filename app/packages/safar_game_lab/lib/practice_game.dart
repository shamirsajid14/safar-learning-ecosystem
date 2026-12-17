import 'package:flutter/material.dart';

import 'games/mango_harvest/harvest_screen.dart';
import 'games/memory_match/memory_screen.dart';
import 'games/shape_sort/shape_screen.dart';
import 'games/firefly_rescue/firefly_screen.dart';
import 'games/river_rangers/river_screen.dart';
import 'games/little_railway_master/railway_screen.dart';
import 'games/jungle_expedition/jungle_screen.dart';
import 'games/penguin_picnic/penguin_screen.dart';
import 'games/garden_guardian/garden_screen.dart';
import 'games/potion_panic/potion_screen.dart';

enum PracticeGame {
  mangoHarvest('practice_mango_harvest'),
  memoryMatch('practice_memory_match'),
  shapeSort('practice_shape_sort'),
  fireflyRescue('practice_firefly_rescue'),
  riverRangers('practice_river_rangers'),
  littleRailwayMaster('practice_little_railway_master'),
  jungleExpedition('practice_jungle_expedition'),
  penguinPicnic('practice_penguin_picnic'),
  gardenGuardian('practice_garden_guardian'),
  potionPanic('practice_potion_panic');

  const PracticeGame(this.activity);

  final String activity;
  static const version = '1.0.0';

  static PracticeGame? forActivity(String? activity) =>
      values.where((game) => game.activity == activity).firstOrNull;

  Widget buildScreen() => switch (this) {
    mangoHarvest => const HarvestScreen(),
    memoryMatch => const MemoryScreen(),
    shapeSort => const ShapeScreen(),
    fireflyRescue => const FireflyScreen(),
    riverRangers => const RiverScreen(),
    littleRailwayMaster => const RailwayScreen(),
    jungleExpedition => const JungleScreen(),
    penguinPicnic => const PenguinScreen(),
    gardenGuardian => const GardenScreen(),
    potionPanic => const PotionScreen(),
  };
}
