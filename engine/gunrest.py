# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The rest of the game's weapons for the Guns tab, so its page holds the whole set: what each
character already has, which the lists to add leave out without a word, and the plain weapons no recipe of guns.py covers (most of
them tools and knives), which Clothes and outfits, Weapons, and the trunk's Weapon locker already add (items.apply). Only read: nothing here is
written to a save.
    held: [{id, label, name, gun, gunLabel, type, words}] every version of a gun and every weapon the character has
    rest: the same rows, without a gun, of the weapons the character has not got and the lists don't offer"""
import itemcatalog
import weapontypes

_CODE = {'lucia': 'L', 'jason': 'J'}


def _tables():
    weapons = {int(e['id'], 16): e for e in itemcatalog.ITEMS if e.get('k') == 'weapon' and e.get('t')}
    kits = {int(e['id'], 16): e for e in itemcatalog.ITEMS if e.get('k') == 'weapon_kit' and not e.get('b') and e.get('t') and e.get('g')}
    return weapons, kits


WEAPONS, KITS = _tables()


def _row(e, gun=None):
    k = int(e['id'], 16)
    g = WEAPONS.get(int(gun, 16)) if gun else None
    return {'id': e['id'], 'label': e['t'], 'name': (g or e).get('n'), 'gun': gun, 'gunLabel': g['t'] if g else None,
            'type': weapontypes.type_of(k, [int(gun, 16)] if gun else ()), 'words': e.get('ww', '')}


def read(view, who, listed):
    """{'held', 'rest'} for one character's inventory (guns._view); listed: the ids (hex) the page's lists already offer."""
    have = {r['item'] for r in view['rows']}
    guids = {r['guid']: r['item'] for r in view['rows'] if r['list'] == 3}
    held = [_row(WEAPONS[k]) for k in WEAPONS if k in have]
    for r in view['rows']:
        e = KITS.get(r['item'])
        if e and r['parent_guid'] in guids:
            gun = '%08x' % guids[r['parent_guid']]
            held.append(_row(e, gun if gun in e['g'] else e['g'][0]))
    once = list({x['id']: x for x in held}.values())
    rest = [_row(e) for k, e in WEAPONS.items() if k not in have and e['id'] not in listed and _CODE[who] in e['c']]
    key = lambda x: (x['label'].lower(), x['id'])
    # the game has six golf clubs and three wrenches under one name each: numbered, so each is told from the others
    for rows in (once, rest):
        for x in rows:
            same = sorted(k for k, e in WEAPONS.items() if e['t'] == x['label']) if x['gun'] is None else []
            x['nth'] = same.index(int(x['id'], 16)) + 1 if len(same) > 1 else None
    return {'held': sorted(once, key=key), 'rest': sorted(rest, key=key)}


def missing(chars, standout_list):
    """The versions no list names, as standoutList's 'left' rows: a reward or ex-con weapon whose own way needs something this
    save doesn't say (standoutList's 'other'). Its gun and the version can still be added as Weapon parts does (items.apply)."""
    seen = {x['id'] for k in ('weapons', 'left') for x in standout_list[k]} | {x['id'] for c in chars for k in ('variants', 'held') for x in c.get(k) or ()}
    ok = [c for c in chars if not c['problem']]
    return [dict(_row(e, e['g'][0]), state='needs_gun', has=[c['key'] for c in ok if any(x['id'] == e['id'] for x in c['held'])])
            for e in sorted(KITS.values(), key=lambda e: e['t'].lower()) if ok and e['id'] not in seen]
