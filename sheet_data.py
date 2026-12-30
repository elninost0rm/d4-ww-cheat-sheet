"""Cheat-sheet data scraped from the Maxroll Whirlwind Barbarian Endgame guide (Equipment tab).

Source: https://maxroll.gg/d4/build-guides/whirlwind-barbarian-guide
Snapshot: 2026-12-30 (author AoinoMiku). Regenerate if the guide changes.
Plain data: edit labels here only if you want shorter wording on the sheet.
"""

import json

DATA = json.loads(r"""
{
  "title": "Whirlwind Barbarian",
  "variant": "Endgame",
  "season": "Season 16 · Tyrael's Gambit",
  "author": "AoinoMiku",
  "updated": "2026-12-30",
  "sourceUrl": "https://maxroll.gg/d4/build-guides/whirlwind-barbarian-guide",
  "priorities": [
    {
      "rank": 1,
      "short": "Cooldown Reduction",
      "name": "Cooldown Reduction",
      "target": "60%"
    },
    {
      "rank": 2,
      "short": "Crit Chance",
      "name": "Critical Strike Chance",
      "target": "100%"
    },
    {
      "rank": 3,
      "short": "Attack Speed",
      "name": "Attack Speed",
      "target": "67.2%+"
    },
    {
      "rank": 4,
      "short": "Max Resource",
      "name": "Maximum Resource",
      "target": "200+"
    },
    {
      "rank": 5,
      "short": "Skill Ranks",
      "name": "Skill Ranks",
      "target": "35+"
    },
    {
      "rank": 6,
      "short": "Crit Damage Mult",
      "name": "Critical Strike Damage Multiplier",
      "target": "As much as possible"
    },
    {
      "rank": 7,
      "short": "Vulnerable Mult",
      "name": "Vulnerable Damage Multiplier",
      "target": "As much as possible"
    },
    {
      "rank": 8,
      "short": "Phys / All Mult",
      "name": "Physical / All Damage Multiplier",
      "target": "Least important"
    },
    {
      "rank": 9,
      "short": "Strength",
      "name": "Strength",
      "target": "2500+"
    }
  ],
  "items": [
    {
      "id": "tuskhelm",
      "slot": "HELM",
      "name": "Tuskhelm of Joritz",
      "group": "helm",
      "mythicOrder": 3,
      "rows": [
        {
          "rank": 1,
          "key": "cdr",
          "label": "Cooldown Reduction",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "maxResource",
          "label": "Maximum Resource",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": null,
          "label": "Unique Effect",
          "mw": false,
          "unique": true
        }
      ],
      "temper": {
        "key": "armor",
        "label": "Armor"
      }
    },
    {
      "id": "chest",
      "slot": "CHEST",
      "name": "Heavenly Strength",
      "group": "chest",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "maxResource",
          "label": "Maximum Resource",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "armor",
          "label": "Armor",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "life",
        "label": "Maximum Life"
      }
    },
    {
      "id": "gohrs",
      "slot": "GLOVES",
      "name": "Gohr's Grips",
      "group": "gloves",
      "mythicOrder": 1,
      "rows": [
        {
          "rank": 1,
          "key": "critChance",
          "label": "Critical Strike Chance",
          "mw": false,
          "unique": false
        },
        {
          "rank": 2,
          "key": "vulnerableMult",
          "label": "Vulnerable Damage Mult",
          "mw": true,
          "unique": false
        },
        {
          "rank": 3,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "skillRanks",
          "label": "Ranks to Whirlwind",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": null,
          "label": "Unique Effect",
          "mw": false,
          "unique": true
        }
      ],
      "temper": {
        "key": "critDamage",
        "label": "Critical Strike Damage"
      }
    },
    {
      "id": "tibaults",
      "slot": "PANTS",
      "name": "Tibault's Will",
      "group": "pants",
      "mythicOrder": 4,
      "rows": [
        {
          "rank": 1,
          "key": "strength",
          "label": "Strength",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "armor",
          "label": "Armor",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "furyRegen",
          "label": "Fury Regeneration",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": "physRes",
          "label": "Physical Resistance",
          "mw": false,
          "unique": false
        },
        {
          "rank": 6,
          "key": null,
          "label": "Unique Effect",
          "mw": false,
          "unique": true
        }
      ],
      "temper": {
        "key": "life",
        "label": "Maximum Life"
      }
    },
    {
      "id": "boots",
      "slot": "BOOTS",
      "name": "Earthstriker's",
      "group": "boots",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "strength",
          "label": "Strength",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "moveSpeed",
          "label": "Movement Speed",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "furyRegen",
          "label": "Fury Regeneration",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "moveSpeed",
        "label": "Movement Speed"
      }
    },
    {
      "id": "amulet",
      "slot": "AMULET",
      "name": "Crushing",
      "group": "amulet",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "cdr",
          "label": "Cooldown Reduction",
          "mw": false,
          "unique": false
        },
        {
          "rank": 2,
          "key": "vulnerableMult",
          "label": "Vulnerable Damage Mult",
          "mw": true,
          "unique": false
        },
        {
          "rank": 3,
          "key": "critChance",
          "label": "Critical Strike Chance",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": "physAllMult",
          "label": "Physical Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 6,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "cdr",
        "label": "Cooldown Reduction"
      }
    },
    {
      "id": "warpath",
      "slot": "LEFT RING",
      "name": "Warpath",
      "group": "rings",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "cdr",
          "label": "Cooldown Reduction",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "vulnerableMult",
          "label": "Vulnerable Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "attackSpeed",
          "label": "Attack Speed",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "cdr",
        "label": "Cooldown Reduction"
      }
    },
    {
      "id": "elementalFate",
      "slot": "RIGHT RING",
      "name": "Elemental Fate",
      "group": "rings",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "cdr",
          "label": "Cooldown Reduction",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "vulnerableMult",
          "label": "Vulnerable Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "attackSpeed",
          "label": "Attack Speed",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "cdr",
        "label": "Cooldown Reduction"
      }
    },
    {
      "id": "channeling",
      "slot": "2H MACE",
      "name": "Channeling",
      "group": "weapons",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "weaponDamage",
          "label": "Weapon Damage",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "critChance",
        "label": "Critical Strike Chance"
      }
    },
    {
      "id": "grandfather",
      "slot": "2H SWORD",
      "name": "The Grandfather",
      "group": "weapons",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "critChance",
          "label": "Critical Strike Chance",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": null,
          "label": "Unique Effect",
          "mw": false,
          "unique": true
        }
      ],
      "temper": {
        "key": "critChance",
        "label": "Critical Strike Chance"
      }
    },
    {
      "id": "ramaladni",
      "slot": "MAIN HAND",
      "name": "Ramaladni's",
      "group": "weapons",
      "mythicOrder": 2,
      "rows": [
        {
          "rank": 1,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "maxResource",
          "label": "Maximum Resource",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 5,
          "key": "physAllMult",
          "label": "Physical Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 6,
          "key": "physAllMult",
          "label": "All Damage Mult",
          "mw": false,
          "unique": false
        },
        {
          "rank": 7,
          "key": null,
          "label": "Unique Effect",
          "mw": false,
          "unique": true
        }
      ],
      "temper": {
        "key": "critChance",
        "label": "Critical Strike Chance"
      }
    },
    {
      "id": "heavyHitting",
      "slot": "OFF HAND",
      "name": "Heavy Hitting",
      "group": "weapons",
      "mythicOrder": null,
      "rows": [
        {
          "rank": 1,
          "key": "critDamageMult",
          "label": "Crit Damage Mult",
          "mw": true,
          "unique": false
        },
        {
          "rank": 2,
          "key": "strength",
          "label": "Strength",
          "mw": false,
          "unique": false
        },
        {
          "rank": 3,
          "key": "life",
          "label": "Maximum Life",
          "mw": false,
          "unique": false
        },
        {
          "rank": 4,
          "key": "physAllMult",
          "label": "Physical Damage Mult",
          "mw": false,
          "unique": false
        }
      ],
      "temper": {
        "key": "critChance",
        "label": "Critical Strike Chance"
      }
    }
  ]
}
""")
