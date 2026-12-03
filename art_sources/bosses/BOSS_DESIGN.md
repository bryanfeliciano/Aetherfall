# Aetherfall boss design and art source — first four mythic bosses

The generated source sheets are original dark fantasy interpretations of classic mythological and tabletop creatures. They follow the existing Aetherfall pixel art direction. No boss mechanics or runtime sprite extraction are part of this checkpoint.

## Manticore
- Distinct airborne and grounded phases, with flybys and visible lift-off, flyby and braking poses.
- Stinger attacks, bite-grab attacks and claw strikes have separate attack states and telegraphs.
- A grab is an abstract temporary gameplay state; plan a solo escape prompt and cooperative interruption opportunity.
- Use the directional sheet for idle and the attack sheet for dedicated attack frames.
- Boss arena needs sufficient clear space for readable flight paths.

## Hydra
- Five independently targetable heads, each with a separate health pool, attack timer, direction and telegraph.
- Poison breath patterns can overlap or stagger; each head's direction and timing should be readable.
- Disabling a head eliminates its attacks for the remainder of the encounter. Other heads continue their own attack cycles.
- Modular body and left/central/right head assets provide a starting point for sprite compositing. Align sockets, normalize anchors, author hit regions, and add directional overlays as needed. Disabled socket uses a magical effect rather than gore.
- Persist per-head health and active state with expedition checkpoints.

## Lich
- The Lich is immune to damage while its phylactery remains intact.
- A distinct glowing gem in its throne room must be destroyed first. Show intact, cracked and destroyed states.
- The Lich uses a broad selection of elemental magic and necromancy, including summoned undead and visible rune-casting states. Its protection can be indicated by a visible arcane link to the gem.
- Once the gem falls, normal damage begins; preserve the objective state when the expedition resumes.

## Dragons
- The encounter takes place within a treasure hoard, with procedural design deferred. Art includes modular gold mounds, chests, vessels, ancient gear and glowing relics.
- Dragon type is selected by the dungeon and determines elemental attacks, resistance and preparation options.
- The dungeon should communicate the element ahead of the encounter through distinct color, environmental evidence, enemy variants and discoveries, allowing the party to prepare suitable gear, wards, potions and spells at a sanctuary.
- Proposed elemental variants for the current rune system:

| Element | Environmental hints | Encounter identity |
|---|---|---|
| Flame | Scorched stone, ember glow, warm amber lighting | Burning zones and fiery breath |
| Frost | Rime, pale crystals, cold-blue masonry | Frost zones and temporary movement effects |
| Storm | Charged-looking crystals and blue-violet light | Arcane lightning patterns |
| Venom | Emerald deposits, green mist and decayed foliage | Poison clouds and stacking fantasy status effects |
| Radiance | White-gold glyphs, luminous stone | Concentrated radiant arcs and ward pulses |
| Void | Dark purple crystals, dim anomalous lighting | Void magic and temporary perception effects |

The player learns the dragon's element from clues before reaching the hoard. The above variants are provisional; deeper individual attacks and countermeasure balance will be refined during implementation.

## Dragon scales and magical equipment
Dragon scales carry unusually high magical saturation and excellent responsiveness to channelled energy. They are a rare, exceptionally strong post-boss crafting ingredient for weapons, armor and spell-channeling equipment such as staffs, scepters and enchanted focuses.

- Weapon components made with scales support unusually strong enchantments and element-specific magical effects.
- Armor incorporates scale plates or scale-reinforced components, providing high protection and affinity toward the source dragon's element.
- Channeling implements use scales to increase magical capacity, improve spell stability and potentially reduce casting cost or recovery time.
- Preserve elemental provenance (Flame, Frost, Storm, Venom, Radiance or Void), rarity, item identity and creator attribution. A scale of one element may behave differently from a scale of another.
- Dragon scale rewards must be server-authoritative and finite per encounter. Crafting requires appropriate profession skill and materials; full balance, recipes, visual overlays and boss loot integration remain pending.

## Expanded boss drops
Dragon fangs, claws, horns and bones retain elemental affinity along with scales. Manticore claws, fangs and stinger support fictional venom-affinity equipment and alchemy. Hydra scales approach dragon-scale physical quality but have narrower magic capacity and versatility; its fangs/claws/essence share venom affinity. Lich drops caster equipment and may contain one-time recoverable items from vanquished parties. See ../boss_loot/LOOT_DESIGN.md.
