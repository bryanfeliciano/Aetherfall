# Project Aetherfall --- engineering handoff

Revision 0.1 \| Browser edition first \| Working title

## Scope and acceptance

Build a first-person cooperative roguelite dungeon crawler with modernized Daggerfall visuals: low-poly 3D rooms, eight-direction pixel sprites, first-person sprite weapons, modular armor overlays, palette swaps, optional lighting. Solo or 1--4 players; private invitations first. COD Zombies-inspired waves, elite encounters, bosses, safe sanctuaries for crafting and commerce. No artificing or artificer class in browser edition. Preserve the standalone RPG vision separately below. All numerical values in this document are proposed unless explicitly described as design requirements.

## Architecture

Rust workspace with `rules` (pure shared logic), `protocol` (serialized messages), `server` (Axum/Tokio, authoritative simulation, SQLite), `client` (Bevy WASM, WebGL2 baseline), `content` (versioned data), `assets` (atlases), and `web` (HTML loader). Serve static client and WebSocket endpoint from same origin. Native server runs on existing Dell G15 Ryzen 5000-series laptop with 32 GB RAM; exact CPU/GPU unknown. Use Tailscale private networking initially; HTTPS/WSS required for secure browser contexts in production. No paid hosting required for local testing. Back up SQLite using its backup API, not by copying an active WAL database blindly. Keep secrets outside repository. Use invite codes, hashed passwords, authenticated sessions, rate limits and bounded message sizes before exposing externally.

Choose compatible current crate versions after checking documentation; starter below pins illustrative versions for a small server only. Rendering integration is deliberately separate. Browser target 720p/30 FPS on weak integrated graphics, host + client 1080p/60 FPS on G15; these are unverified goals. 30 Hz server tick, AI decisions 5 Hz, render independently; interpolate remote entities, predict local movement and reconcile with server snapshots. No rendering on server. Bounded queues and simulation budgets. Use spatial grid for nearby queries; unload cleared rooms when safe. Seeded generation with generator version; store seed and authoritative checkpoint, not entire world mesh. Use integer currency and deterministic ordering for transactions. Do not promise cross-platform floating-point determinism; server is source of truth.

## First executable milestone: networking and rules smoke test

The following files are a starting implementation, not a finished game. The server exposes a local health endpoint and a WebSocket command loop; the rules crate contains testable resource, wave and wallet primitives. The socket is deliberately loopback-only and unauthenticated for development. It does not yet implement shared lobbies, combat geometry or persistence. Do not expose it publicly. Work should create these files, install the Rust toolchain if available, run formatting/tests, then replace the smoke-test socket with authenticated shared sessions.

### `Cargo.toml`

``` toml
[workspace]
resolver = "2"
members = ["crates/rules", "crates/server"]
```

### `crates/rules/Cargo.toml`

``` toml
[package]
name = "aetherfall-rules"
version = "0.1.0"
edition = "2021"
[dependencies]
serde = { version = "1", features = ["derive"] }
```

### `crates/rules/src/lib.rs`

``` rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
pub enum Class { Warrior, Berserker, Paladin, Rogue, Ranger, Wizard,
    Sorcerer, Warlock, Cleric, Necromancer, Summoner, Druid, Monk, Spellsword }

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Resources { pub hp: u32, pub stamina: u32, pub mana: u32 }
impl Default for Resources {
    fn default() -> Self { Self { hp: 100, stamina: 100, mana: 50 } }
}
impl Resources {
    pub fn spend_stamina(&mut self, cost: u32) -> bool {
        match self.stamina.checked_sub(cost) {
            Some(v) => { self.stamina = v; true }, None => false
        }
    }
    pub fn damage(&mut self, amount: u32) { self.hp = self.hp.saturating_sub(amount); }
}

#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub struct Wallet { carried: u64, banked: u64 }
impl Wallet {
    pub fn credit(&mut self, amount: u64) -> bool {
        if let Some(v) = self.carried.checked_add(amount) { self.carried = v; true } else { false }
    }
    pub fn deposit(&mut self, amount: u64, sanctuary: bool) -> bool {
        if !sanctuary { return false; }
        match (self.carried.checked_sub(amount), self.banked.checked_add(amount)) {
            (Some(c), Some(b)) => { self.carried = c; self.banked = b; true }, _ => false
        }
    }
    pub fn on_death(&mut self) { self.carried = 0; }
    pub fn balances(&self) -> (u64,u64) { (self.carried,self.banked) }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
pub enum Phase { Combat, Sanctuary, Ended }
#[derive(Debug, Serialize, Deserialize)]
pub struct Expedition { pub wave: u32, pub phase: Phase, pub remaining: u32, pub party: u8 }
impl Expedition {
    pub fn new(party: u8) -> Self {
        let party = party.clamp(1,4);
        Self { wave: 1, phase: Phase::Combat, remaining: enemy_count(1,party), party }
    }
    // Only call after authoritative simulation confirms an enemy death.
    pub fn enemy_defeated(&mut self) {
        if self.phase != Phase::Combat || self.remaining == 0 { return; }
        self.remaining -= 1;
        if self.remaining == 0 {
            if self.wave % 5 == 0 { self.phase = Phase::Sanctuary; }
            else { self.advance(); }
        }
    }
    pub fn resume(&mut self) { if self.phase == Phase::Sanctuary { self.advance(); } }
    fn advance(&mut self) {
        self.wave = self.wave.saturating_add(1);
        self.remaining = enemy_count(self.wave,self.party);
        self.phase = Phase::Combat;
    }
}
pub fn enemy_count(wave: u32, party: u8) -> u32 {
    (3 + wave.min(30)) * (u32::from(party.clamp(1,4)) + 1) / 2
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn banking_survives_death() {
        let mut w = Wallet::default(); assert!(w.credit(100));
        assert!(!w.deposit(30,false)); assert!(w.deposit(30,true));
        w.on_death(); assert_eq!(w.balances(),(0,30));
    }
    #[test] fn stamina_cannot_underflow() {
        let mut r = Resources::default(); assert!(!r.spend_stamina(101));
        assert_eq!(r.stamina,100);
    }
    #[test] fn sanctuary_after_fifth_wave() {
        let mut e = Expedition::new(1);
        for _ in 0..5 { let n=e.remaining; for _ in 0..n { e.enemy_defeated(); } }
        assert_eq!(e.phase,Phase::Sanctuary); e.resume(); assert_eq!(e.wave,6);
    }
}
```

### `crates/server/Cargo.toml`

``` toml
[package]
name = "aetherfall-server"
version = "0.1.0"
edition = "2021"
[dependencies]
aetherfall-rules = { path = "../rules" }
axum = { version = "0.8", features = ["ws"] }
tokio = { version = "1", features = ["macros", "rt-multi-thread", "net"] }
serde_json = "1"
```

### `crates/server/src/main.rs`

``` rust
use axum::{Router, routing::get, extract::ws::{WebSocketUpgrade, WebSocket, Message}, response::IntoResponse};
use aetherfall_rules::Resources;

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/health", get(|| async { "ok" }))
        .route("/ws", get(upgrade));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(listener, app).await
}
async fn upgrade(ws: WebSocketUpgrade) -> impl IntoResponse {
    ws.max_message_size(4096).on_upgrade(session)
}
async fn session(mut socket: WebSocket) {
    let mut resources = Resources::default();
    while let Some(Ok(msg)) = socket.recv().await {
        let Message::Text(text) = msg else { continue; };
        match text.as_str() {
            "status" => {},
            "test_stamina" => { resources.spend_stamina(10); },
            _ => { if socket.send(Message::Text("invalid command".into())).await.is_err() { break; } continue; }
        }
        let Ok(payload) = serde_json::to_string(&resources) else { break; };
        if socket.send(Message::Text(payload.into())).await.is_err() { break; }
    }
}
```

Run `cargo fmt --all`, `cargo test --workspace`, `cargo run -p aetherfall-server`. Check `http://127.0.0.1:3000/health`. Browser console smoke test: `const s = new WebSocket('ws://127.0.0.1:3000/ws'); s.onmessage = e => console.log(e.data); s.onopen = () => s.send('status');`. Use a local page, not an HTTPS page that blocks insecure sockets. No Rust compiler is available in the current preparation environment, so compilation has not been verified.

## Implementation contracts for subsequent milestones

### Characters and combat

Data-driven class definitions, attributes (strength, dexterity, agility, constitution, endurance, intelligence, wisdom, willpower, spirit, vitality), resources HP/stamina/mana/ki, proficiency and EP. Multiclass advancement and capped feats; level sacrifice for feats/cantrips increases regain cost; exact rates TBD. Race presets human, elves, dwarf, orc, gnome, dragonborn, revenant and other original fantasy ancestries as approved; hybrid ancestry data separate from appearance. Paladin/cleric divine health and restoration, monk living tattoo inscriptions and bodily tolerance, warlock patron-specific affinities. Timing-based attacks, parries, blocks, wards, dodges, stance changes, fictional firearm interrupts if later included. Use attack state machine windup/active/recovery; authoritative collision and resource checks. Game damage is abstract, not a real injury model. Use simplified energy, momentum and material tolerance for consistent fantasy interactions. Never accept client damage or loot claims. Input message sequence, tick, movement axes, aim and action ID; server snapshot includes tick, acknowledged input, entity transforms, animation and resources. Party readiness controls sanctuary exit. Solo scaling adjusts density, coordination and resource pressure rather than merely HP. Test disconnect/rejoin, simultaneous hits and party wipe.

### Magic and martial systems

Aspects -\> rune components -\> connected spell graphs. Manual drawing UI plus optional snapping; store geometry separately from typed graph. Grimoire lists required aspects, recipes, discoveries and experiments. Compile server-side into bounded operations; validate known components, typed ports, energy budget, complexity, stability, class affinity, node count and target limits. Reject cycles initially; bounded delayed effects use scheduled events. No arbitrary code or unrestricted scripts. Cache by canonical graph hash plus rules version. Backlash on failed in-world casting, visible circle fractures. Physics-inspired abstract elemental interactions, conservation, heat transfer, fictional gravity, wards and counterspells. No artificing, PLC or general programmable automation in this edition. Basic recharge enchantments may be added after core spell system. Legendary spell recovery unlocks all constituent components, proficiency still earned. Martial editor uses stance nodes and move transitions with bounded sequences, resource costs and animation compatibility. Schools inspired by boxing, karate, kickboxing, Muay Thai, taekwondo and fantasy strong-fist techniques; original names/assets. Mastery reduces drawbacks and unlocks evolved techniques. Adaptive boss observes spell signatures, learns counters and eventually replicates within budget; no omniscience.

### Equipment, professions and sprites

Item instance ID, definition version, owner, component IDs, material IDs, durability, enchantment IDs, EP, appearance layers, creator and provenance. Material properties hardness/toughness/ductility/density and magical capacity abstracted; alloys and treatments use game-defined recipes. Smithing permits reconfiguration, repair, evolving material grafts, and relic reforging; conserve material and EP, no duplication. Enchanting uses component-specific capacity, Words of Power, extraction into secondary media, reapplication. Alchemy uses fictional ingredients, interactive brewing, experimentation and research; record known properties and recipes. Tailoring/leatherworking for clothing and storage. Professions independent of class, class affinities grant advantages. Shared crafting chest with permissions and transaction locks; contributor attribution; NPC services for missing specialties. Equipment design UI selects blade/guard/grip/pommel, armor pieces, trims, finishes, colors, heraldry, engravings and aura. Cosmetic overlays do not change stats; functional components do. Use eight-direction sprite layers with common anchors, animation IDs, occlusion ordering, palette masks and atlas batching. First-person sprites separate. Original medieval heraldry subtly inspired by Warhammer chapters; replace exact protected insignias/names before public distribution unless licensed. Concept art is reference, not production atlas. Character creation simple presets, race/class, body, face/hair/colors/name; descendants appearance only.

### Dungeon, loot and inventory

Seeded room graph from validated templates, spawn points, navigation and connectivity checks. Wave director uses threat budgets and class synergy; elite every five waves and boss every ten as provisional cadence; safe sanctuary after milestones. Expedition finite or endless; private co-op, solo, hardcore/legacy options. Personalized class-specific rewards based on actual class investment; actual enemy equipment remains authentic. Universal materials/currency. Inventory grid initially limited; backpack and bag of holding expand storage; no recursive bags; stack limits, equipped items separate. Server validates placement and capacity. Sanctuary offers repair, merchants, banking, crafting, spell testing and ready vote. Checkpoint at sanctuary; resume only from committed snapshot.

### Persistence, legacy and community

SQLite migrations for accounts, characters, runs, checkpoints, item instances, item components, ownership, wallet ledger, marketplace listings, archive records, echoes, discoveries and lineage. Currency integer copper units (100 copper/silver, 100 silver/gold provisional). Bank deposits at sanctuary persist; carried currency lost on qualifying death. Aether Exchange listings escrow actual items; atomic purchase debits buyer, transfers item, credits seller and records ledger; depth/proficiency gates prevent early-game bypass. Idempotency keys for retries; no client-supplied prices or ownership assertions accepted without validation. Use SQLite foreign keys, WAL, transactions and unique constraints. Archive records equipment, spells, martial techniques, alchemy and fallen players; inspect public stats, creator can publish full recipes, otherwise discovery required. Echo snapshots immutable and versioned; record appearance, equipment, abilities and behavior summary; generate eligible encounters by depth and class relevance. Loot recovered as new instance with provenance, not duplicate of active item; define echo reward limits to prevent farming. Do not publish private account identifiers. Random descendants: ancestry from generated family tree, mixed traits and talents, appearance customization only; one selected ancestral relic. Relic judges worthiness or power, unlocks secrets, can be reforged into preferred form while preserving identity and EP; split forms share identity, no duplication. Exact legacy eligibility, death rules, deposit limits and economy balancing TBD. GM encounters opt-in and no punitive losses from GM intervention.

## Milestones and acceptance tests

1.  Workspace compiles; rules tests and loopback socket smoke test pass.
2.  Browser renders one textured room, first-person movement, collision and one directional skeleton; measure frame time and memory.
3.  Two clients join same authoritative session; movement interpolation, disconnect and reconnect tested.
4.  Combat vertical slice: sword, shield, ward, one spell, resource checks, skeleton AI; no client-authoritative damage.
5.  Wave director, sanctuary, class loot, inventory and checkpoint; complete a short expedition solo and co-op.
6.  Data-driven classes, spell graph editor and martial stance editor; invalid graphs rejected; bounded execution tested.
7.  Smithing, metallurgy, enchanting, alchemy, tailoring, modular sprites and collaborative crafting; verify conservation and inventory invariants.
8.  Persistent accounts, banking, exchange, archive, echoes, relics; test double purchase, duplicate requests, death and backup restore.
9.  Private alpha: benchmark host and weak client, test four players, profile AI/spells, document known bugs, package source and release.

At every milestone run formatting, linting, unit/integration tests and actual browser smoke tests where supported. Record commands and results, never claim unrun tests passed. Package source ZIP, README, dependency lockfile, asset licenses, Windows server executable and web build when compilation succeeds. Provide startup script, local URL, backup instructions and known limitations. Keep server credentials and personal data out of release. User must run host or arrange hosting; a downloaded build is not an always-on service.

## Future standalone RPG --- preserve, do not implement in browser MVP

Persistent seed-generated Daggerfall-scale world with chunk streaming, fast travel, regional ecosystems, flora/fauna and cultures, underground dwarven fortresses and forest druid settlements, local crafting traditions, kingdoms and political overthrow questlines, armies and academia supporting campaign, campaign story undecided, D&D-inspired fantasy physiology and pantheon as temporary references (original/licensed lore for release), standard mounts and limited tameable companions, necromancer zombies. Full artificing with magical PLC logic, energy harvesting/storage, automation and portable workstations; interdisciplinary magical engineering. Full physics-inspired spellcraft, martial schools, metallurgy, alchemy and enchanting; evolving EP equipment, hardcore and ascension into NPCs, alignment-dependent patrons/secret bosses, generational world history, GM encounters and persistent co-op. Preserve original design rather than replacing it with the browser edition. Numerical balance and exact campaign remain open.

## Work handoff instruction

Use this document as a starting specification, not as proof of completed implementation. Create a real repository in the working environment; start with milestone 1, fix compilation issues, report actual results and package artifacts. Do not attempt all milestones in one unverified build. Keep a decision log and update this specification as the user approves changes. No paid services without approval. Preserve the sprite aesthetic and deferred standalone scope. Ask only when a decision materially blocks progress; otherwise use documented provisional defaults.

## Unreleased browser edition expansion — regional enemy concepts
These original regional enemies now spawn and use the initial versions of their abilities. Advanced encounter behavior, including water emergence, remains planned.

| Region | Enemy | Encounter role |
|---|---|---|
| Crypt of Embers | Cinder Husk | Undead creature that leaves brief magical ember zones, forcing repositioning. |
| Glacial Catacombs | Rimebound Guardian | Heavy frost construct whose temporary ward weakens after different rune effects. |
| Scholastic Undercroft | Inkbound Familiar | Animated book-and-ink creature that disrupts a spell circle briefly. |
| Scholastic Undercroft | Failed Conjuration | Unstable magical familiar that splits into weaker echoes once. |
| Serpent Cistern | Jade Serpent | Ancient carved serpent animated by magic, which changes between coiled defensive and exposed offensive states. |
| Serpent Cistern | Drowned Custodian | Slow spectral guardian that emerges near cistern water and retreats into a ward. |
| Veiled Archive | Hourglass Revenant | Temporarily alters recovery timing with a conspicuous arcane effect. |
| Veiled Archive | Silent Archivist | Observes repeated spell signatures and changes its magical resistance. |
| All regions | Mimic | Already implemented chest encounter; later variants may use original regional chest skins. |

Proposed rare regional bosses: Ashen Castellan, Rimebound Colossus, The Unwritten Lecturer, Emerald Coil, and Keeper of the Unseen Hour. Bosses should combine the region's mechanics and adaptive behavior; avoid making every enemy simply a higher-health pursuer. The Warden remains the initial adaptive boss.

## Unreleased spell circle and martial progression
A new character has three basic elemental Bolt spells in grimoire slots. Clear the first wave to unlock inscription and custom style training. Successful casts advance the circle from one to four rings at 4, 12 and 25 uses. Form and modifier requirements prevent early access to complex graphs. Each ring holds one typed rune, with the first rune determining the core effect. Efficient and Quickening modifiers trade raw output against resource use or activation time. Repeated successful casting also improves mastery. The 0.8.1 preview supports bounded adjacent-ring link compilation and six predefined single-stroke glyphs; unrestricted connected graph recognition remains planned.

Custom martial training starts with two move slots, expanding to three and four after 6 and 15 landed melee attacks. A sequence cycles through abstract moves, with recovery and resource costs enforced server-side. At level three optional fantasy augmentations give tradeoffs: Stonehide, Quickstep, Emberheart. Conditional moves and three named style profiles are implemented in 0.8.1; schools, class affinities and additional visual pose sets remain planned.

## Mythic boss expansion — unreleased art checkpoint
Four new original boss families are specified: Manticore, Hydra, Lich, and elemental Dragon. Detailed encounter requirements, source atlas inventory, animation notes and the dragon hoard concept are preserved in art_sources/bosses/BOSS_DESIGN.md. Alpha 0.8 implements the initial versions of these encounters, larger chambers, separate Hydra heads, the Lich objective, and elemental dragon hints and loot. More elaborate arenas, pose articulation and balance remain planned.

Dragon scales are a premier magical equipment material due to their exceptional magical saturation and responsiveness. Element-specific scales can be incorporated into high-tier weapons, armor and spell-channeling implements, affecting enchantment capacity, protection, elemental affinity, spell stability and efficiency. Preserve their source element and provenance. See art_sources/bosses/BOSS_DESIGN.md for the full requirement.

Boss loot families and their crafting art are defined in art_sources/boss_loot/LOOT_DESIGN.md. The Lich's treasury may recover previous party equipment with provenance and a one-time recovery rule. Manticore/Hydra components carry fictional venom affinity; Hydra scales are physically near dragon quality but have more limited magical capability.

## Input accessibility and Xbox controller support
Future browser edition releases must support Xbox-compatible controllers through the browser Gamepad API alongside keyboard/mouse. Support analog movement and camera look, adjustable dead zones and sensitivity, remappable combat and interaction bindings, grimoire/ability selection, pause/menu access and controller-friendly navigation through inventory, sanctuary and crafting screens. Provide a controller-friendly alternative to drawing runes and constructing martial styles, with familiar A/B/X/Y and shoulder-button prompts. Verify connected/disconnected gamepads, accidental repeated inputs, and simultaneous keyboard/controller use. The unreleased build now includes standard-mapped analog controls, independent sensitivity and dead-zone presets, quick favorites, controller navigation of existing structured editors and a fullscreen game interface. Controller and keyboard action rebinding remains a future milestone. Physical-controller verification and browser tests remain pending. The quick menus do not pause a cooperative expedition.

### Primary and backup weapons
Classes start with two equipped weapons: the existing class primary and a lighter dagger or short sword. Let players assign an owned weapon to the backup slot at a sanctuary, quickly switch during expeditions, and keep per-weapon progression and appearance. The active weapon retains the existing combat/crafting entry point; the other weapon and active-slot identity persist independently. A weapon swap follows attack recovery and adds a brief commitment window. Caster backup attacks use stamina and remain available at zero mana. Keyboard B and controller tap Y swap; holding Y retains the secondary class power. Favorites recognize both slots and an awakened ancestral relic. Descendants receive a new class-appropriate backup alongside their starting primary.

### Revised Xbox layout
X opens favorites; LB/RB open and navigate inventory or the current menu list. D-pad left/right changes menu tabs, including Spells. Outside menus, A holds sprint, B evades, LT guards or raises a ward, RT attacks (casts with staff/scepter), Y taps swap and holds secondary ability. D-pad up interacts, down heals, left casts and right uses primary class power. Stick clicks retain pebble and stance actions. Keyboard left Shift sprints; right mouse/right Shift guards. Sprint and ward are resource-bound and authoritative.
