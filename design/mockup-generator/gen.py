import json, math, os, sys

ROOT = sys.argv[1]

# App name as shown in the header and on the About page (upper case in the UI).
# Martin's name for the app is "SC GlassOrb" (2026-12-19, spelling confirmed by him).
APP_NAME = 'SC GLASSORB'

THEMES = {
    't1': dict(font="'Saira', system-ui, sans-serif",
               fonturl='https://fonts.googleapis.com/css2?family=Saira:wght@400;500;600;700&amp;display=swap',
               bg='#060b11', panel='#0d1620', raised='#14222f', line='#27425c', txt='#e8f2fb', dim='#93adc4',
               acc='#4cc2ff', acctxt='#03131f', ok='#5ad8a4', warn='#ffb547', crit='#ff6464',
               r='3px', br='4px', bw='1px', head='line', onfill=False,
               mfr='RSI', ship='CONSTELLATION ANDROMEDA'),
    't1b': dict(font="'Oxanium', system-ui, sans-serif",
                fonturl='https://fonts.googleapis.com/css2?family=Oxanium:wght@400;500;600;700&amp;display=swap',
                bg='#060609', panel='#0c0c11', raised='#2c2b3b', line='#6b6890', txt='#f3f1fc', dim='#bab6d8',
                acc='#d2ccf7', acctxt='#12101f', ok='#8fe3b4', warn='#f5a033', crit='#ff5c47',
                r='0px', br='0px', bw='1px', head='tab', onfill=False, cham=10, lamp_bright=True, dynfoot=True, raised_on='#47455f', led_off='#45435c',
                mfr='RSI', ship='CONSTELLATION ANDROMEDA'),
    't2': dict(font="'Chakra Petch', system-ui, sans-serif",
               fonturl='https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;500;600;700&amp;display=swap',
               bg='#090c07', panel='#12180f', raised='#1b2416', line='#3f502d', txt='#ecf1de', dim='#a8b491',
               acc='#b9dc5c', acctxt='#101902', ok='#7fe090', warn='#f5a83a', crit='#ff6352',
               r='0px', br='0px', bw='1px', head='tab', onfill=False,
               mfr='ANVIL', ship='C8X PISCES EXPEDITION'),
    't3': dict(font="'Barlow Condensed', system-ui, sans-serif",
               fonturl='https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&amp;display=swap',
               bg='#0d0d0c', panel='#191917', raised='#262623', line='#4d4b41', txt='#f4f2e9', dim='#b5b2a4',
               acc='#ffc928', acctxt='#1b1500', ok='#74d391', warn='#ff9d42', crit='#ff5b4e',
               r='12px', br='12px', bw='2px', head='stripe', onfill=True,
               mfr='ARGO', ship='MOLE'),
}

T = {}
DARK = '#1c1200'


def phead(title, right=''):
    t = T
    if t['head'] == 'tab':
        left = (f'<h2 style="margin: 0; font-size: 17px; font-weight: 700; letter-spacing: 0.1em; color: {t["acctxt"]}; '
                f'background: {t["acc"]}; padding: 2px 10px; white-space: nowrap">{title}</h2>'
                f'<span aria-hidden="true" style="flex: 1; height: 2px; background: {t["line"]}"></span>')
    elif t['head'] == 'stripe':
        left = (f'<span aria-hidden="true" style="width: 28px; height: 14px; border-radius: 3px; flex: none; '
                f'background: repeating-linear-gradient(135deg, {t["acc"]} 0 5px, {t["acctxt"]} 5px 10px)"></span>'
                f'<h2 style="margin: 0; font-size: 21px; font-weight: 700; letter-spacing: 0.08em; color: {t["txt"]}; white-space: nowrap">{title}</h2>'
                f'<span aria-hidden="true" style="flex: 1"></span>')
    else:
        left = (f'<span aria-hidden="true" style="width: 8px; height: 8px; background: {t["acc"]}; flex: none"></span>'
                f'<h2 style="margin: 0; font-size: 18px; font-weight: 600; letter-spacing: 0.12em; color: {t["dim"]}; white-space: nowrap">{title}</h2>'
                f'<span aria-hidden="true" style="flex: 1; height: 1px; background: {t["line"]}"></span>')
    return f'<div style="display: flex; align-items: center; gap: 10px; flex: none; min-height: 24px">{left}{right}</div>'


def panel(title, inner, style='', right=''):
    t = T
    head = phead(title, right) if title else ''
    return (f'<section style="background: {t["panel"]}; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; padding: 14px; '
            f'box-sizing: border-box; display: flex; flex-direction: column; gap: 10px; min-width: 0; min-height: 0; {style}">{head}{inner}</section>')


def _p(d):
    return f'<path d="{d}"></path>'


def _c(cx, cy, r, fill=False):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"' + (' fill="currentColor" stroke="none"' if fill else '') + '></circle>'


def _r(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}"></rect>'


_SH = 'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z'
# Own drawings on a 24 px grid, 2 px stroke. No game artwork.
ICONS = {
    'gear': _p('M6 3h12M12 3v10M12 9l5-6') + _c(12, 17, 4),
    'vtol': _p('M3 7h18M7 7v5M17 7v5M4.5 16l2.5 3 2.5-3M14.5 16l2.5 3 2.5-3'),
    'lights': _p('M10 6a6 6 0 0 0 0 12zM14 8h6M14 12h7M14 16h6'),
    'coupled': _c(9, 12, 5) + _c(15, 12, 5),
    'gsafe': _p(_SH) + '<text x="12" y="15.5" text-anchor="middle" font-size="9" font-weight="700" fill="currentColor" stroke="none">G</text>',
    'stick': _p('M5 20h14M12 20V9') + _c(12, 6, 3),
    'limiter': _p('M4 17a8 8 0 1 1 16 0M12 17l4-6M3 21h18'),
    'gravity': _p('M3 21c5-4 13-4 18 0M12 3v10M8 9l4 4 4-4'),
    'prox': _p('M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4') + _r(9, 9, 6, 6),
    'power': _p('M12 3v8M7.5 6.5a7.5 7.5 0 1 0 9 0'),
    'engine': _p('M8 3h8l2 8H6zM9 15v3M12 15v6M15 15v3'),
    'shield': _p(_SH),
    'weapons': _c(12, 12, 6) + _p('M12 2v7M12 15v7M2 12h7M15 12h7'),
    'quantum': _c(12, 12, 2.5) + _p('M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3'),
    'nav': _p('M12 3l7 17-7-4-7 4z'),
    'scm': _p('M5 12l7-7 7 7M5 19l7-7 7 7'),
    'route': _c(5, 18, 2) + _c(19, 6, 2) + _p('M7 17c5-1 4-9 10-10'),
    'star': _p('M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z'),
    'mining': _p('M4 20l3-6 5-1 4 3 1 4zM20 3l-7 8'),
    'laser': _p('M3 12h7M10 12l10-5M10 12l10 5'),
    'module': _p('M12 3l7 4v10l-7 4-7-4V7zM12 9v6M9 12h6'),
    'jettison': _r(6, 3, 12, 9) + _p('M12 15v6M8.5 17.5L12 21l3.5-3.5'),
    'scan': _p('M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M8 12h8'),
    'ping': _c(12, 12, 1.5, True) + _c(12, 12, 5) + _c(12, 12, 9),
    'zoomin': _c(10, 10, 6) + _p('M15 15l5 5M7.5 10h5M10 7.5v5'),
    'zoomout': _c(10, 10, 6) + _p('M15 15l5 5M7.5 10h5'),
    'atc': _p('M9 21V11h6v10M7 11h10l-1.5-5h-7zM12 6V3'),
    'eject': _p('M12 4l7 9H5zM5 18h14'),
    'transform': _p('M4 9h14l-3-3M20 15H6l3 3'),
    'ready': _c(12, 12, 9) + _p('M8 12l3 3 5-6'),
    'plus': _c(12, 12, 9) + _p('M8 12h8M12 8v8'),
    'minus': _c(12, 12, 9) + _p('M8 12h8'),
    'doors': _r(5, 3, 14, 18) + _p('M12 3v18M9 12h.01M15 12h.01'),
    'pad': _r(4, 4, 16, 16) + _p('M9 8v8M15 8v8M9 12h6'),
    'dock': _p('M3 8h6v8H3M21 8h-6v8h6M9 12h6'),
    'salvage': _p('M3 21l7-7M10 14l7-11 4 4-11 7z'),
    'reset': _p('M4 12a8 8 0 1 0 3-6.2M4 4v5h5'),
    'focusl': _c(7, 12, 3.5, True) + _c(17, 12, 3) + _p('M3 20h18'),
    'focusr': _c(7, 12, 3) + _c(17, 12, 3.5, True) + _p('M3 20h18'),
    'focusall': _c(7, 12, 3.5, True) + _c(17, 12, 3.5, True) + _p('M3 20h18'),
    'fracture': _r(4, 4, 16, 16) + _p('M12 4l-2 5 4 3-3 4 1 4'),
    'disint': _p('M4 4h8v16H4z') + _c(16, 7, 1.3, True) + _c(19.5, 11, 1.3, True) + _c(16, 15, 1.3, True) + _c(20, 19, 1.3, True),
    'modifier': _p('M4 7h3M12 7h8M4 17h9M18 17h2') + _c(9.5, 7, 2.5) + _c(15.5, 17, 2.5),
    'spacein': _p('M10 4v16M14 4v16M2 12h5M5 10l2 2-2 2M22 12h-5M19 10l-2 2 2 2'),
    'spaceout': _p('M10 4v16M14 4v16M7 12H2M4 10l-2 2 2 2M17 12h5M20 10l2 2-2 2'),
    'axis': _p('M12 3v18M3 12h18M9 6l3-3 3 3M18 9l3 3-3 3'),
    'gimbal': _c(12, 9, 4) + _p('M12 2v3M12 13v4M8 21l4-4 4 4M5 21h14'),
    'pip': _c(9, 15, 5) + _c(18, 6, 1.6, True) + _p('M13 11l3-3'),
    'stagger': _p('M3 7h9M12 12h9M3 17h9'),
    'lock': _r(5, 11, 14, 10) + _p('M8 11V7a4 4 0 0 1 8 0v4'),
    'hail': _p('M4 5h16v10H10l-6 5z'),
    'amp': _p('M2 12c3-6 17-6 20 0-3 6-17 6-20 0z') + _c(12, 12, 3),
    'mobi': _p('M7 5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2zM10 17h4'),
    'helmet': _p('M4 19v-5a8 8 0 0 1 16 0v5zM10 13h10'),
    'torch': _p('M8 3h8l-2 6h-4zM10 9v12h4V9'),
    'wipe': _p('M3 16a9 9 0 0 1 18 0M12 16l5-8'),
    'bag': _r(5, 8, 14, 13) + _p('M9 8V5h6v3'),
    'emote': _c(12, 12, 9) + _p('M8.5 14.5c2 2 5 2 7 0M9 9.5h.01M15 9.5h.01'),
    'ptt': _p('M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3M8.5 21h7'),
    'emotes': _c(10, 11, 7) + _p('M7 13c1.5 1.5 4.5 1.5 6 0M8 9h.01M12 9h.01M17 7.5a7 7 0 0 1 0 9M20 5.5a10 10 0 0 1 0 13'),
    # Status symbols for the vitals panel (on foot). Own drawings.
    'heart': _p('M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.2A4 4 0 0 1 19 10c0 5.5-7 10-7 10z'),
    'oxygen': _c(9, 14, 5) + _c(17, 7, 3) + _c(19, 15, 1.5),
    'bodytemp': _p('M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0zM12 10v7'),
    'exttemp': _p('M7 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0zM9 10v7M15 5h5M15 9h4M15 13h3'),
    'hunger': _p('M7 3v18M4.5 3v5a2.5 2.5 0 0 0 5 0V3M17 21V3c-2.5 1.5-3.5 5-3.5 8.5H17'),
    'thirst': _p('M12 3c4 5 6.5 8.5 6.5 11.5a6.5 6.5 0 0 1-13 0C5.5 11.5 8 8 12 3zM9 15a3 3 0 0 0 3 3'),
    'pressure': _p('M4.5 17a8.5 8.5 0 1 1 15 0zM12 14l4-5M7.5 11.5l1 .5M12 7v1M16.5 11.5l-1 .5'),
    'radiation': _c(12, 12.5, 1.5, True) + _p('M14.0 9.0L16.8 4.3A9.5 9.5 0 0 0 7.3 4.3L10.0 9.0A4 4 0 0 1 14.0 9.0zM8.0 12.5L2.5 12.5A9.5 9.5 0 0 0 7.2 20.7L10.0 16.0A4 4 0 0 1 8.0 12.5zM14.0 16.0L16.8 20.7A9.5 9.5 0 0 0 21.5 12.5L16.0 12.5A4 4 0 0 1 14.0 16.0z'),
    'intox': _p('M9.5 3h5M10.5 3v6l-5.5 9.5A1.7 1.7 0 0 0 6.5 21h11a1.7 1.7 0 0 0 1.5-2.5L13.5 9V3M7.5 15h9') + _c(11, 18, 0.6, True) + _c(14, 17, 0.6, True),
}
ICON_FOR = {
    'LANDING GEAR': 'gear', 'VTOL': 'vtol', 'LIGHTS': 'lights', 'COUPLED': 'coupled', 'G-SAFE': 'gsafe', 'ESP': 'stick',
    'SPEED LIMITER': 'limiter', 'GRAVITY COMP': 'gravity', 'PROX ASSIST': 'prox', 'POWER': 'power', 'ENGINES': 'engine',
    'SHIELDS': 'shield', 'WEAPONS': 'weapons', 'QUANTUM': 'quantum', 'QUANTUM DRIVE': 'quantum', 'NAV MODE': 'nav', 'SCM MODE': 'scm',
    'MASTER MODE NAV': 'nav', 'MASTER MODE SCM': 'scm', 'QUANTUM NAV': 'route', 'STARMAP': 'star', 'MINING MODE': 'mining',
    'LASER TYPE': 'laser', 'MODULE 1': 'module', 'MODULE 2': 'module', 'MODULE 3': 'module', 'JETTISON CARGO': 'jettison',
    'SCAN MODE': 'scan', 'SCAN': 'scan', 'RADAR PING': 'ping', 'FOCUS −': 'zoomout', 'FOCUS +': 'zoomin', 'ATC REQUEST': 'atc',
    'EJECT': 'eject', 'TRANSFORM': 'transform', 'FLIGHT READY': 'ready', 'LIMIT −': 'minus', 'LIMIT +': 'plus',
    'LOADING AREA': 'pad', 'DOCKING REQ': 'dock', 'DOORS': 'doors', 'DOOR LOCK': 'lock', 'HAIL TARGET': 'hail', 'LIGHT AMP': 'amp',
    'MOBIGLAS': 'mobi', 'HELMET': 'helmet', 'FLASHLIGHT': 'torch', 'VISOR WIPE': 'wipe', 'INVENTORY': 'bag',
    'GIMBALS': 'gimbal', 'PIP': 'pip', 'STAGGER': 'stagger',
    'SALVAGE MODE': 'salvage', 'GIMBAL': 'gimbal', 'RESET GIMBAL': 'reset', 'FOCUS LEFT': 'focusl', 'FOCUS RIGHT': 'focusr', 'FOCUS ALL': 'focusall',
    'FRACTURE': 'fracture', 'DISINTEGRATE': 'disint', 'MODIFIER': 'modifier', 'SPACING −': 'spacein', 'SPACING +': 'spaceout', 'AXIS': 'axis',
    'SALUTE': 'emote', 'WAVE': 'emote', 'CHEER': 'emote', 'EMOTES': 'emotes', 'LAST EMOTE': 'emote', 'PUSH TO TALK': 'ptt',
}
ICON_NAMES = [
    ('gear', 'Landing gear'), ('vtol', 'VTOL'), ('lights', 'Lights'), ('coupled', 'Coupled'), ('gsafe', 'G-safe'), ('stick', 'ESP'),
    ('limiter', 'Speed limiter'), ('plus', 'Limit up'), ('minus', 'Limit down'), ('gravity', 'Gravity comp'), ('prox', 'Prox assist'),
    ('power', 'Power'), ('engine', 'Engines'), ('shield', 'Shields'), ('weapons', 'Weapons'), ('nav', 'NAV mode'), ('scm', 'SCM mode'),
    ('quantum', 'Quantum drive'), ('route', 'Quantum nav'), ('star', 'Starmap'), ('atc', 'ATC request'), ('ready', 'Flight ready'),
    ('mining', 'Mining mode'), ('laser', 'Laser type'), ('module', 'Mining module'), ('jettison', 'Jettison cargo'), ('scan', 'Scan'),
    ('ping', 'Radar ping'), ('zoomin', 'Scan focus up'), ('zoomout', 'Scan focus down'), ('transform', 'Transform'), ('doors', 'Doors'),
    ('eject', 'Eject'), ('pad', 'Loading area'), ('dock', 'Docking request'), ('lock', 'Door lock'), ('hail', 'Hail target'),
    ('amp', 'Light amp'), ('mobi', 'mobiGlas'), ('helmet', 'Helmet'), ('torch', 'Flashlight'), ('wipe', 'Visor wipe'),
    ('bag', 'Inventory'), ('emote', 'Emote'), ('emotes', 'Emote picker'), ('ptt', 'Push to talk'), ('gimbal', 'Gimbal'), ('pip', 'PIP lead / lag'), ('stagger', 'Staggered fire'),
    ('salvage', 'Salvage mode'), ('reset', 'Reset gimbal'), ('focusl', 'Focus left'), ('focusall', 'Focus all'), ('focusr', 'Focus right'),
    ('fracture', 'Fracture'), ('disint', 'Disintegrate'), ('modifier', 'Modifier'), ('spacein', 'Beam closer'), ('spaceout', 'Beam wider'), ('axis', 'Spacing axis'),
]


def icon(name, size, color):
    return (f'<svg aria-hidden="true" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="flex: none; color: {color}">{ICONS[name]}</svg>')


def box(bg, bcol, bwid=None, bst='solid', c=None, radius=None):
    t = T
    bwid = bwid or t['bw']
    if not t.get('cham'):
        return f'background: {bg}; border: {bwid} {bst} {bcol}; border-radius: {radius or t["br"]};'
    c = c or t['cham']
    w = max(0.75, float(bwid[:-2]) / 2 + 0.25)

    def g(ang, pos):
        return (f'linear-gradient({ang}deg, transparent calc(50% - {w}px), {bcol} calc(50% - {w}px), {bcol} calc(50% + {w}px), '
                f'transparent calc(50% + {w}px)) {pos} / {c}px {c}px no-repeat')
    return (f'background: {g(135, "left top")}, {g(45, "right top")}, {g(135, "right bottom")}, {g(45, "left bottom")}, {bg}; '
            f'border: {bwid} {bst} {bcol}; '
            f'clip-path: polygon({c}px 0, calc(100% - {c}px) 0, 100% {c}px, 100% calc(100% - {c}px), calc(100% - {c}px) 100%, {c}px 100%, 0 calc(100% - {c}px), 0 {c}px);')


def rawtile(label, state, bg=None, bcol=None, bst='solid', bwid=None, labc=None, stc=None, ledc=None, tag='', size='m', extra='', style=''):
    t = T
    lab_fs, st_fs, pad, led_h = {'s': (16, 24, '8px 12px', 4), 'm': (19, 30, '12px 14px', 6), 'l': (21, 34, '14px 16px', 8)}[size]
    bg, bcol, bwid = bg or t['raised'], bcol or t['line'], bwid or t['bw']
    labc, stc = labc or t['txt'], stc or t['dim']
    ic = icon(ICON_FOR[label], {'s': 24, 'm': 32, 'l': 44}[size], stc) if label in ICON_FOR else ''
    lab_ls = '0.06em'
    if size == 'm' and max(len(w) for w in label.split()) >= 9:
        lab_fs, lab_ls = 16, '0.02em'
    led = (f'<span aria-hidden="true" style="align-self: stretch; height: {led_h}px; border-radius: {t["r"]}; background: {ledc}"></span>' if ledc else '')
    tagel = (f'<span style="font-size: 15px; font-weight: 700; letter-spacing: 0.04em; background: {t["warn"]}; color: {DARK}; '
             f'padding: 2px 8px; border-radius: {t["r"]}; white-space: nowrap">{tag}</span>' if tag else '')
    return (f'<button type="button" style="font-family: inherit; {box(bg, bcol, bwid, bst)} '
            f'padding: {pad}; display: flex; flex-direction: column; justify-content: space-between; align-items: flex-start; gap: 4px; '
            f'text-align: left; min-width: 0; min-height: 0; cursor: pointer; {style}">'
            f'<span style="align-self: stretch; display: flex; justify-content: space-between; align-items: flex-start; gap: {4 if size == "s" else 6}px">'
            f'<span style="flex: 1; min-width: 0; font-size: {lab_fs}px; font-weight: 600; letter-spacing: {lab_ls}; line-height: 1.1; color: {labc}">{label.replace("DISINTEGRATE", "DISINTE&shy;GRATE")}</span>{"" if size == "s" else ic}</span>'
            f'{tagel}'
            f'<span style="align-self: stretch; display: flex; justify-content: space-between; align-items: center; gap: 6px">'
            f'<span style="font-size: {st_fs}px; font-weight: 700; line-height: 1; color: {stc}; white-space: nowrap">{state}</span>{ic if size == "s" else ""}</span>{extra}{led}</button>')


def tog(label, state, on=False, kind='toggle', size='m', tag='', style=''):
    t = T
    k = dict(size=size, tag=tag, style=style)
    if kind == 'toggle':
        k['ledc'] = t.get('led_off', t['line'])
        if on and t['onfill']:
            k.update(bg=t['acc'], bcol=t['acc'], labc=t['acctxt'], stc=t['acctxt'], ledc=t['acctxt'])
        elif on:
            k.update(bcol=t['acc'], stc=t['acc'], ledc=t['acc'])
            if t.get('raised_on'):
                k.update(bg=t['raised_on'], stc='#ffffff')
    if kind == 'go':
        k.update(bg=t['acc'], bcol=t['acc'], labc=t['acctxt'], stc=t['acctxt'])
    if kind == 'hold':
        k.update(bcol=t['crit'], stc=t['crit'])
    if tag:
        k.update(bcol=t['warn'], bwid='3px')
    return rawtile(label, state, **k)


def lamp(code, lvl='nominal', h=56, fs=22):
    t = T
    bg, col, bcol, bst = 'transparent', t['dim'], t['line'], 'solid'
    if t.get('lamp_bright'):
        col, bcol = t['txt'], t['dim']
    if lvl == 'minor':
        bg, col, bcol = t['warn'], DARK, t['warn']
    elif lvl == 'major':
        bg, col, bcol = t['crit'], '#1f0606', t['crit']
    elif lvl == 'off':
        bst = 'dashed'
    return (f'<div style="flex: 1; min-width: 0; height: {h}px; box-sizing: border-box; display: flex; align-items: center; justify-content: center; '
            f'{box(bg, bcol, t["bw"], bst, 8, t["r"])} font-size: {fs}px; font-weight: 700; '
            f'letter-spacing: 0.06em; color: {col}">{code}</div>')


LAMPS = [('PWR', 'nominal'), ('WPN', 'off'), ('THR', 'nominal'), ('SHLD', 'minor'), ('COOL', 'nominal'),
         ('QDRV', 'nominal'), ('RADR', 'nominal'), ('PROX', 'minor'), ('HIT', 'nominal'), ('MISL', 'nominal')]


def lamps(h=56, fs=22, items=LAMPS):
    return ''.join(lamp(c, l, h, fs) for c, l in items)


def stat(label, val, unit='', vs=40, color=None):
    t = T
    u = (f'<span style="font-size: {max(16, int(vs * 0.45))}px; font-weight: 500; color: {t["dim"]}; margin-left: 6px">{unit}</span>' if unit else '')
    return (f'<div style="display: flex; flex-direction: column; gap: 4px; min-width: 0">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}; white-space: nowrap">{label}</span>'
            f'<span style="font-size: {vs}px; font-weight: 600; line-height: 1; color: {color or t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">{val}{u}</span></div>')


def bar(label, pct, color=None):
    t = T
    return (f'<div style="display: flex; flex-direction: column; gap: 6px; min-width: 0">'
            f'<div style="display: flex; justify-content: space-between; align-items: baseline">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}; white-space: nowrap">{label}</span>'
            f'<span style="font-size: 24px; font-weight: 600; line-height: 1; color: {t["txt"]}; font-variant-numeric: tabular-nums">{pct} %</span></div>'
            f'<div style="height: 14px; background: {t["raised"]}; border: 1px solid {t["line"]}; border-radius: {t["r"]}; overflow: hidden">'
            f'<div style="width: {pct}%; height: 100%; background: {color or t["acc"]}"></div></div></div>')


def tape(hdg=247, w=760, h=64, vis=730):
    t = T
    cx, px = w / 2, 9
    p = []
    for d in range(hdg - 45, hdg + 46):
        if d % 5 == 0:
            x = cx + (d - hdg) * px
            major = d % 10 == 0
            p.append(f'<line x1="{x:.0f}" y1="{h}" x2="{x:.0f}" y2="{h - (18 if major else 10)}" stroke="{t["dim"]}" stroke-width="2"></line>')
            if major and abs(d - hdg) > 9 and abs(x - cx) <= vis / 2 - 24:
                p.append(f'<text x="{x:.0f}" y="30" text-anchor="middle" font-size="21" font-weight="600" fill="{t["dim"]}">{d % 360:03d}</text>')
    p.append(f'<rect x="{cx - 54:.0f}" y="1" width="108" height="44" rx="{t["r"][:-2]}" fill="{t["bg"]}" stroke="{t["acc"]}" stroke-width="2"></rect>')
    p.append(f'<text x="{cx:.0f}" y="34" text-anchor="middle" font-size="30" font-weight="700" fill="{t["txt"]}">{hdg}°</text>')
    p.append(f'<polygon points="{cx - 9:.0f},45 {cx + 9:.0f},45 {cx:.0f},57" fill="{t["acc"]}"></polygon>')
    return (f'<svg role="img" aria-label="Heading {hdg} degrees" viewBox="0 0 {w} {h}" width="100%" height="{h}" preserveAspectRatio="xMidYMid slice" '
            f'style="display: block; border-bottom: 2px solid {t["line"]}">{"".join(p)}</svg>')


def shield(size=180, vals=(100, 91, 38, 86)):
    t = T
    R = 84
    p = []
    for center, pct in zip((-90, 0, 90, 180), vals):
        a0, a1 = math.radians(center - 36), math.radians(center + 36)
        col = t['acc'] if pct >= 60 else t['warn'] if pct >= 30 else t['crit']
        p.append(f'<path d="M{100 + R * math.cos(a0):.1f} {100 + R * math.sin(a0):.1f} A{R} {R} 0 0 1 {100 + R * math.cos(a1):.1f} {100 + R * math.sin(a1):.1f}" '
                 f'fill="none" stroke="{col}" stroke-width="12"></path>')
    p.append(f'<polygon points="100,42 116,84 124,136 112,158 88,158 76,136 84,84" fill="{t["raised"]}" stroke="{t["dim"]}" stroke-width="2"></polygon>')
    p.append(f'<line x1="92" y1="84" x2="108" y2="84" stroke="{t["dim"]}" stroke-width="2"></line>')
    return (f'<svg role="img" aria-label="Shield faces, top view" viewBox="0 0 200 200" width="{size}" height="{size}" style="flex: none; display: block">{"".join(p)}</svg>')


def shield_list(vs=30):
    t = T
    return (f'<div style="flex: 1; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 12px; align-content: center">'
            f'{stat("FRONT", "100", "%", vs)}{stat("REAR", "38", "%", vs, t["warn"])}{stat("LEFT", "86", "%", vs)}{stat("RIGHT", "91", "%", vs)}</div>')


def mark():
    t = T
    return (f'<svg aria-hidden="true" viewBox="0 0 32 32" width="32" height="32" style="flex: none">'
            f'<polygon points="8,2 30,2 30,24 24,30 2,30 2,8" fill="none" stroke="{t["acc"]}" stroke-width="2.5"></polygon>'
            f'<rect x="11" y="11" width="10" height="10" fill="{t["acc"]}"></rect></svg>')


def brand(short=False):
    t = T
    note = 'UNOFFICIAL' if short else 'UNOFFICIAL FAN TOOL'
    return (f'<div style="display: flex; align-items: center; gap: 12px; flex: none">{mark()}'
            f'<div style="display: flex; flex-direction: column; gap: 2px; line-height: 1.1">'
            f'<h1 style="margin: 0; font-size: 20px; font-weight: 700; letter-spacing: 0.1em; color: {t["txt"]}; white-space: nowrap">' + APP_NAME + '</h1>'
            f'<span style="font-size: 14px; font-weight: 600; letter-spacing: 0.14em; color: {t["dim"]}; white-space: nowrap">{note}</span></div></div>')


def shipblock(fs=22, who=None):
    t = T
    top, name = who or (t['mfr'] + ' · PILOT', t['ship'])
    return (f'<div style="display: flex; flex-direction: column; gap: 2px; line-height: 1.1; flex: none">'
            f'<span style="font-size: 14px; font-weight: 600; letter-spacing: 0.14em; color: {t["dim"]}">{top}</span>'
            f'<span style="font-size: {fs}px; font-weight: 600; letter-spacing: 0.04em; color: {t["txt"]}; white-space: nowrap">{name}</span></div>')


def live():
    t = T
    return (f'<div style="display: flex; align-items: center; gap: 8px; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; padding: 0 12px; height: 48px; box-sizing: border-box; flex: none">'
            f'<span aria-hidden="true" style="width: 10px; height: 10px; border-radius: 50%; background: {t["ok"]}"></span>'
            f'<span style="font-size: 17px; font-weight: 700; letter-spacing: 0.08em; color: {t["txt"]}">LIVE</span>'
            f'<span style="font-size: 16px; font-weight: 500; color: {t["dim"]}; white-space: nowrap">20 Hz</span></div>')


def plainbtn(label, h=48, fs=17, active=False, style=''):
    t = T
    bg, col, bcol = (t['acc'], t['acctxt'], t['acc']) if active else ('transparent', t['txt'], t['line'])
    return (f'<button type="button" style="font-family: inherit; height: {h}px; padding: 0 14px; {box(bg, bcol, c=8)} color: {col}; '
            f'font-size: {fs}px; font-weight: 600; letter-spacing: 0.08em; white-space: nowrap; cursor: pointer; {style}">{label}</button>')


def tri(size=30):
    t = T
    return (f'<svg aria-hidden="true" viewBox="0 0 30 30" width="{size}" height="{size}" style="flex: none">'
            f'<polygon points="15,3 28,27 2,27" fill="none" stroke="{t["warn"]}" stroke-width="2.5" stroke-linejoin="round"></polygon>'
            f'<line x1="15" y1="12" x2="15" y2="19" stroke="{t["warn"]}" stroke-width="2.5"></line><circle cx="15" cy="23" r="1.6" fill="{t["warn"]}"></circle></svg>')


def seg(w=130, h=76, fs=30, mode='SCM'):
    t = T
    on = f'{box(t["acc"], t["acc"])} color: {t["acctxt"]}'
    off = f'{box(t["raised"], t["line"])} color: {t["dim"]}'
    nav, scm = (on, off) if mode == 'NAV' else (off, on)
    pn, ps = (' aria-pressed="true"', '') if mode == 'NAV' else ('', ' aria-pressed="true"')
    base = f'font-family: inherit; width: {w}px; height: {h}px; font-size: {fs}px; font-weight: 700; letter-spacing: 0.06em; cursor: pointer;'
    return (f'<div style="display: flex; flex-direction: column; gap: 6px; flex: none">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">MASTER MODE</span>'
            f'<div style="display: flex; gap: 8px">'
            f'<button type="button"{pn} style="{base} {nav}">NAV</button>'
            f'<button type="button"{ps} style="{base} {scm}">SCM</button>'
            f'</div></div>')


def speed(fs=128):
    t = T
    return (f'<div style="display: flex; flex-direction: column; gap: 4px; flex: none">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">SPEED</span>'
            f'<span style="font-size: {fs}px; font-weight: 700; line-height: 0.82; color: {t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">187'
            f'<span style="font-size: {int(fs * 0.26)}px; font-weight: 500; color: {t["dim"]}; margin-left: 10px">m/s</span></span></div>')


CTRL9 = [('LANDING GEAR', 'UP', False), ('VTOL', 'OFF', False), ('LIGHTS', 'ON', True),
         ('COUPLED', 'ON', True), ('G-SAFE', 'ON', True), ('ESP', 'ON', True),
         ('SPEED LIMITER', 'ON', True), ('GRAVITY COMP', 'ON', True), ('PROX ASSIST', 'ON', True)]


def grid(cols, rows, inner, gap=10, style=''):
    return (f'<div style="flex: 1; min-height: 0; display: grid; grid-template-columns: repeat({cols}, minmax(0, 1fr)); '
            f'grid-template-rows: repeat({rows}, minmax(0, 1fr)); gap: {gap}px; {style}">{inner}</div>')


def power_row():
    return (f'<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; flex: 1; min-height: 0">'
            f'{tog("POWER", "ON", True, size="s")}{tog("ENGINES", "ON", True, size="s")}{tog("SHIELDS", "ON", True, size="s")}{tog("WEAPONS", "OFF", False, size="s")}</div>')


def qt_row(btn_w=160):
    t = T
    return (f'<div style="display: flex; gap: 14px; flex: 1; min-height: 0; align-items: stretch">'
            f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: space-between">'
            f'<span style="font-size: 21px; font-weight: 600; color: {t["txt"]}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">ARC-L1 Wide Forest Station</span>'
            f'<div style="display: flex; gap: 28px">{stat("DISTANCE", "24.6", "Gm", 30)}{stat("ETA", "06:42", "", 30)}</div></div>'
            f'{tog("QUANTUM", "ENGAGE", kind="go", size="s", style=f"width: {btn_w}px; flex: none")}</div>')


def defence_row():
    # Martin's canvas note (2026-12-19): the quantum window shows only in NAV master mode; in SCM this panel
    # shows defence instead. The API reports the countermeasure counts but has no launch action (combat is
    # excluded), so the counts are read-only. Martin said yes to the three SCM actions that do exist.
    t = T

    def cnt(label, val):
        return (f'<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 8px">'
                f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">{label}</span>'
                f'<span style="font-size: 32px; font-weight: 600; line-height: 1; color: {t["txt"]}; font-variant-numeric: tabular-nums">{val}</span></div>')
    return (f'<div style="flex: 1; min-height: 0; display: flex; gap: 14px; align-items: stretch">'
            f'<div style="width: 116px; flex: none; display: flex; flex-direction: column; justify-content: space-around">{cnt("DECOY", "24")}{cnt("NOISE", "18")}</div>'
            f'<div style="flex: 1; min-width: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px">'
            f'{tog("GIMBALS", "LOCK", True, size="s")}{tog("PIP", "LEAD", kind="press", size="s")}{tog("STAGGER", "OFF", False, size="s")}</div></div>')


def mode_panel(mode='SCM'):
    t = T
    if mode == 'NAV':
        return panel('QUANTUM', qt_row(), 'height: 158px; flex: none', chip('CALIBRATED', t['ok']))
    return panel('DEFENCE', defence_row(), 'height: 158px; flex: none', chip('SCM', t['acc']))


def chip(text, color):
    t = T
    return (f'<span style="font-size: 16px; font-weight: 700; letter-spacing: 0.08em; color: {color}; border: 1px solid {color}; '
            f'border-radius: {t["r"]}; padding: 1px 8px; white-space: nowrap">{text}</span>')


def root(inner):
    t = T
    return (f'<div style="width: 1920px; height: 720px; box-sizing: border-box; background: {t["bg"]}; color: {t["txt"]}; font-family: {t["font"]}; '
            f'display: flex; flex-direction: column; overflow: hidden">{inner}</div>')


def ctl(items):
    out = []
    for it in items:
        label, state, on = it[0], it[1], it[2]
        kind = it[3] if len(it) > 3 else 'toggle'
        out.append(tog(label, state, on, kind))
    return grid(3, 3, ''.join(out))


def a_header(active, who=None, setup=False):
    t = T
    tabs = ''.join(plainbtn(n, active=(n == active)) for n in ['FLIGHT', 'QUANTUM', 'LANDING', 'MINING', 'SALVAGE', 'SCAN', 'ON FOOT'])
    return (f'<header style="height: 64px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 16px; padding: 0 16px; '
            f'background: {t["panel"]}; border-bottom: {t["bw"]} solid {t["line"]}">{brand()}{shipblock(who=who)}'
            f'<nav aria-label="Pages" style="flex: 1; display: flex; justify-content: center; gap: 6px; min-width: 0">{tabs}'
            f'{plainbtn("AUTO PAGE · ON", style=f"margin-left: 10px; color: {t["dim"]}")}</nav>{live()}{plainbtn("SETUP", active=setup)}</header>')


def a_center_flight(mode='SCM'):
    t = T
    return (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; align-items: flex-end; justify-content: space-between; gap: 24px">{speed(128)}{seg(mode=mode)}'
        f'<div style="display: flex; flex-direction: column; gap: 16px; flex: none">{stat("G-FORCE", "1.4", "G", 36)}{stat("VERT SPEED", "+12", "m/s", 36)}</div></div>'
        f'<div style="display: flex; flex-direction: column; gap: 6px"><span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">HEADING</span>{tape(247, 760, 68)}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 20px; align-items: end">'
        f'{stat("ALTITUDE", "2,340", "m", 40)}{stat("RADAR ALT", "180", "m", 40, t["warn"])}{stat("ATMOSPHERE", "0.82", "", 40)}{bar("BOOST", 76)}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">{bar("HYDROGEN FUEL", 64)}{bar("QUANTUM FUEL", 81)}</div></div>')


def a_right(third):
    t = T
    return (f'<div style="width: 540px; flex: none; display: flex; flex-direction: column; gap: 12px; min-height: 0">'
            + panel('SHIELDS', f'<div style="flex: 1; min-height: 0; display: flex; align-items: center; gap: 20px">{shield(190)}{shield_list(32)}</div>', 'flex: 1', chip('79 %', t['txt']))
            + panel('', power_row(), 'height: 110px; flex: none') + third + '</div>')


def a_alert(title, subline, action=''):
    t = T
    if t.get('dynfoot'):
        # Martin's canvas notes (2026-12-19): the alert takes no permanent space. It appears in the middle of the
        # bottom row only while a rule is active; the lamps then shrink into two groups of five at the edges.
        act = (f'<button type="button" style="font-family: inherit; align-self: stretch; min-width: 220px; padding: 0 24px; background: {t["warn"]}; color: {DARK}; border: 0; border-radius: {t["br"]}; '
               f'font-size: 22px; font-weight: 700; letter-spacing: 0.05em; white-space: nowrap; cursor: pointer">{action}</button>' if action else '')
        return (f'<div role="status" style="flex: 1; min-width: 0; box-sizing: border-box; display: flex; align-items: center; gap: 14px; background: {t["raised"]}; '
                f'border: 2px solid {t["warn"]}; border-radius: {t["r"]}; padding: 0 0 0 14px">{tri(34)}'
                f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px">'
                f'<span style="font-size: 21px; font-weight: 700; letter-spacing: 0.03em; color: {t["warn"]}; white-space: nowrap">{title}</span>'
                f'<span style="font-size: 16px; color: {t["dim"]}; white-space: nowrap">{subline}</span></div>{act}'
                f'<button type="button" style="font-family: inherit; align-self: stretch; padding: 0 20px; background: transparent; color: {t["txt"]}; border: 0; border-left: 1px solid {t["line"]}; '
                f'font-size: 18px; font-weight: 600; letter-spacing: 0.08em; white-space: nowrap; cursor: pointer">DISMISS</button></div>')
    act = (f'<button type="button" style="font-family: inherit; height: 52px; padding: 0 22px; background: {t["warn"]}; color: {DARK}; border: 0; border-radius: {t["br"]}; '
           f'font-size: 21px; font-weight: 700; letter-spacing: 0.05em; white-space: nowrap; cursor: pointer">{action}</button>' if action else '')
    return (f'<div role="status" style="width: 820px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 14px; background: {t["raised"]}; '
            f'border: 2px solid {t["warn"]}; border-radius: {t["r"]}; padding: 0 8px 0 14px">{tri()}'
            f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px">'
            f'<span style="font-size: 21px; font-weight: 700; letter-spacing: 0.03em; color: {t["warn"]}; white-space: nowrap">{title}</span>'
            f'<span style="font-size: 16px; color: {t["dim"]}; white-space: nowrap">{subline}</span></div>{act}{plainbtn("DISMISS", 52)}</div>')


def a_quiet():
    t = T
    if t.get('dynfoot'):
        return ''
    return (f'<div style="width: 820px; flex: none; box-sizing: border-box; display: flex; align-items: center; padding: 0 16px; '
            f'border: {t["bw"]} dashed {t["line"]}; border-radius: {t["r"]}">'
            f'<span style="font-size: 18px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">NO ACTIVE ALERTS</span></div>')


def a_frame(active, left, center, right, alert, lamp_items=LAMPS, who=None):
    fst = 'height: 92px; flex: none; box-sizing: border-box; display: flex; gap: 12px; padding: 12px; align-items: stretch'
    if T.get('dynfoot') and alert:
        grp = 'width: 452px; flex: none; display: flex; gap: 8px'
        footer = (f'<footer style="{fst}"><div aria-label="Annunciators, first group" style="{grp}">{lamps(68, 20, lamp_items[:5])}</div>{alert}'
                  f'<div aria-label="Annunciators, second group" style="{grp}">{lamps(68, 20, lamp_items[5:])}</div></footer>')
    elif lamp_items is None:
        # No lamp row (On foot, Martin 2026-12-21). An alert still shows here, full width, only while it is active.
        footer = f'<footer style="{fst}">{alert}</footer>' if alert else ''
    else:
        footer = (f'<footer style="{fst}">'
                  f'<div aria-label="Annunciators" style="flex: 1; min-width: 0; display: flex; gap: 8px">{lamps(68, 23, lamp_items)}</div>{alert}</footer>')
    pad = '12px' if not footer else '12px 12px 0'
    main = f'<main style="flex: 1; min-height: 0; display: flex; gap: 12px; padding: {pad}">{left}{center}{right}</main>'
    return root(a_header(active, who) + main + footer)


CALM = [(c, 'nominal' if c == 'PROX' else l) for c, l in LAMPS]


def layout_a():
    t = T
    third = mode_panel('SCM') if t.get('dynfoot') else panel('QUANTUM', qt_row(), 'height: 158px; flex: none', chip('CALIBRATED', t['ok']))
    return a_frame('FLIGHT',
                   panel('FLIGHT CONTROLS', ctl(CTRL9), 'width: 568px; flex: none'),
                   panel('FLIGHT INSTRUMENTS', a_center_flight(), 'flex: 1', chip('SCM', t['acc'])),
                   a_right(third),
                   a_alert('RADAR ALT 180 m · LANDING GEAR UP', 'Suggested action. Nothing is sent until you tap.', 'DEPLOY GEAR'))


def layout_a_quiet():
    t = T
    return a_frame('FLIGHT',
                   panel('FLIGHT CONTROLS', ctl(CTRL9), 'width: 568px; flex: none'),
                   panel('FLIGHT INSTRUMENTS', a_center_flight('NAV'), 'flex: 1', chip('NAV', t['acc'])),
                   a_right(mode_panel('NAV')), a_quiet(), CALM)


def layout_a_quantum():
    t = T
    left = panel('QUANTUM CONTROLS', ctl([
        ('NAV MODE', 'ON', True), ('SCM MODE', 'OFF', False), ('QUANTUM NAV', 'ON', True),
        ('STARMAP', 'TAP', False, 'press'), ('LANDING GEAR', 'UP', False), ('VTOL', 'OFF', False),
        ('COUPLED', 'ON', True), ('G-SAFE', 'ON', True), ('LIGHTS', 'ON', True)]), 'width: 568px; flex: none')
    engage = rawtile('QUANTUM DRIVE', 'ENGAGE', bst='dashed', size='l', style='width: 300px; flex: none',
                     extra=f'<span style="font-size: 16px; font-weight: 600; color: {t["dim"]}; white-space: nowrap">Waiting for calibration · 62 %</span>')
    center_inner = (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; flex-direction: column; gap: 4px"><span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">DESTINATION</span>'
        f'<span style="font-size: 44px; font-weight: 600; line-height: 1.05; color: {t["txt"]}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">ARC-L1 Wide Forest Station</span></div>'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">{stat("DISTANCE", "24.6", "Gm", 96)}{stat("ETA", "06:42", "", 96)}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">{bar("DRIVE SPOOL", 100)}{bar("CALIBRATION", 62, t["warn"])}</div>'
        f'<div style="display: flex; gap: 20px; align-items: stretch; height: 130px">'
        f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: space-between">{bar("QUANTUM FUEL", 81)}{bar("HYDROGEN FUEL", 64)}</div>{engage}</div></div>')
    third = panel('FLIGHT', f'<div style="flex: 1; min-height: 0; display: flex; align-items: center; justify-content: space-between; gap: 16px">'
                            f'{stat("SPEED", "187", "m/s", 34)}{stat("HEADING", "247°", "", 34)}{stat("ALTITUDE", "2,340", "m", 34)}</div>',
                  'height: 158px; flex: none', chip('NAV', t['acc']))
    return a_frame('QUANTUM', left, panel('QUANTUM TRAVEL', center_inner, 'flex: 1', chip('CALIBRATING', t['warn'])), a_right(third), a_quiet(), CALM)


def layout_a_mining():
    t = T
    left = panel('MINING CONTROLS', ctl([
        ('MINING MODE', 'ON', True), ('LASER TYPE', 'TAP', False, 'press'), ('JETTISON CARGO', 'HOLD 2 s', False, 'hold'),
        ('MODULE 1', 'TAP', False, 'press'), ('MODULE 2', 'TAP', False, 'press'), ('MODULE 3', 'TAP', False, 'press'),
        ('SCAN MODE', 'OFF', False), ('RADAR PING', 'HOLD', False, 'press'), ('LIGHTS', 'ON', True)]), 'width: 568px; flex: none')
    scan = (f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; flex: 1; min-height: 0">'
            f'{tog("SCAN", "TAP", kind="press", size="s")}{tog("FOCUS −", "TAP", kind="press", size="s")}{tog("FOCUS +", "TAP", kind="press", size="s")}</div>')
    return a_frame('MINING', left,
                   panel('FLIGHT INSTRUMENTS', a_center_flight(), 'flex: 1', chip('SCM', t['acc'])),
                   a_right(panel('SCANNING', scan, 'height: 158px; flex: none')),
                   a_alert('SHLD · REAR SHIELD 38 %', 'Alert only. No action is suggested for this rule.'), CALM)


def big(label, val, unit, fs=128, color=None):
    t = T
    return (f'<div style="display: flex; flex-direction: column; gap: 4px; flex: none">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">{label}</span>'
            f'<span style="font-size: {fs}px; font-weight: 700; line-height: 0.82; color: {color or t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">{val}'
            f'<span style="font-size: {int(fs * 0.26)}px; font-weight: 500; color: {t["dim"]}; margin-left: 10px">{unit}</span></span></div>')


def lines(rows, gap=2):
    t = T
    out = []
    for label, val in rows:
        out.append(f'<div style="display: flex; flex-direction: column; gap: {gap}px; min-width: 0">'
                   f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">{label}</span>'
                   f'<span style="font-size: 22px; font-weight: 600; line-height: 1.15; color: {t["txt"]}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{val}</span></div>')
    return ''.join(out)


def location_panel(style, compact=True):
    """compact: two lines for the flight pages; compact=False: the on-foot list, one line pair above the other (Martin, 2026-12-21)."""
    t = T
    if compact:
        inner = (f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between">'
                 f'{lines([("PLACE", "Stanton › Crusader › Orison"), ("JURISDICTION", "Crusader Industries")])}</div>')
    else:
        inner = (f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 8px">'
                 f'{lines([("SYSTEM", "Stanton"), ("BODY", "Crusader"), ("PLACE", "Orison · Providence Platform"), ("JURISDICTION", "Crusader Industries")], gap=0)}</div>')
    return panel('LOCATION', inner, style, chip('ARMISTICE ZONE', t['ok']))


def layout_a_landing():
    t = T
    left = panel('LANDING CONTROLS', ctl([
        ('LANDING GEAR', 'DOWN', True), ('VTOL', 'ON', True), ('LIGHTS', 'ON', True),
        ('ATC REQUEST', 'TAP', False, 'press'), ('LOADING AREA', 'TAP', False, 'press'), ('DOCKING REQ', 'TAP', False, 'press'),
        ('PROX ASSIST', 'ON', True), ('DOORS', 'CLOSED', False), ('DOOR LOCK', 'LOCKED', True)]), 'width: 568px; flex: none')
    center_inner = (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; align-items: flex-end; justify-content: space-between; gap: 24px">{big("RADAR ALT", "42", "m", 128)}{big("VERT SPEED", "−3", "m/s", 96)}'
        f'<div style="display: flex; flex-direction: column; gap: 16px; flex: none">{stat("SPEED", "12", "m/s", 36)}{stat("TOUCHDOWN", "AIRBORNE", "", 30)}</div></div>'
        f'<div style="display: flex; flex-direction: column; gap: 6px"><span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">HEADING</span>{tape(92, 760, 68)}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 20px; align-items: end">'
        f'{stat("ALTITUDE", "1,206", "m", 40)}{stat("ATMOSPHERE", "0.94", "", 40)}{stat("G-FORCE", "1.0", "G", 40)}{bar("BOOST", 100)}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">{bar("HYDROGEN FUEL", 61)}{bar("QUANTUM FUEL", 74)}</div></div>')
    return a_frame('LANDING', left, panel('APPROACH', center_inner, 'flex: 1', chip('GEAR DOWN', t['ok'])),
                   a_right(location_panel('height: 158px; flex: none')), a_quiet(), CALM)


def layout_a_scan():
    t = T
    left = panel('SCAN CONTROLS', ctl([
        ('SCAN MODE', 'ON', True), ('SCAN', 'TAP', False, 'press'), ('RADAR PING', 'HOLD', False, 'press'),
        ('FOCUS −', 'TAP', False, 'press'), ('FOCUS +', 'TAP', False, 'press'), ('HAIL TARGET', 'TAP', False, 'press'),
        ('LIGHT AMP', 'OFF', False), ('LIGHTS', 'ON', True), ('COUPLED', 'ON', True)]), 'width: 568px; flex: none')
    return a_frame('SCAN', left,
                   panel('FLIGHT INSTRUMENTS', a_center_flight(), 'flex: 1', chip('SCM', t['acc'])),
                   a_right(mode_panel('SCM')), a_quiet(), CALM)


def layout_a_salvage():
    t = T
    left = panel('SALVAGE CONTROLS', ctl([
        ('SALVAGE MODE', 'ON', True), ('GIMBAL', 'FREE', False), ('RESET GIMBAL', 'TAP', False, 'press'),
        ('FOCUS LEFT', 'TAP', False, 'press'), ('FOCUS ALL', 'TAP', False, 'press'), ('FOCUS RIGHT', 'TAP', False, 'press'),
        ('FRACTURE', 'TAP', False, 'press'), ('DISINTEGRATE', 'TAP', False, 'press'), ('MODIFIER', 'TAP', False, 'press')]), 'width: 568px; flex: none')
    beam = (f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; flex: 1; min-height: 0">'
            f'{tog("SPACING −", "TAP", kind="press", size="s")}{tog("SPACING +", "TAP", kind="press", size="s")}{tog("AXIS", "TAP", kind="press", size="s")}</div>')
    return a_frame('SALVAGE', left,
                   panel('FLIGHT INSTRUMENTS', a_center_flight(), 'flex: 1', chip('SCM', t['acc'])),
                   a_right(panel('BEAM', beam, 'height: 158px; flex: none')), a_quiet(), CALM)


# Keyframes for the vitals panel: the ECG trace runs, the heart marker pulses. 78 bpm = 0.77 s per beat.
VITALS_CSS = ('@keyframes ecgrun{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}'
              '@keyframes beat{0%,100%{transform:scale(1);opacity:.85}12%{transform:scale(1.35);opacity:1}30%{transform:scale(1)}}')
BOARD_CSS = {'A-OnFoot.dc.html': VITALS_CSS, 'A-OnFoot-Emotes.dc.html': VITALS_CSS}


SUIT_W = 120


def _capsule(ax, ay, ar, bx, by, br):
    """Tapered capsule between two circles, as one closed path."""
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    f = lambda v: f'{v:.1f}'
    p1 = (ax + nx * ar, ay + ny * ar); p2 = (bx + nx * br, by + ny * br)
    p3 = (bx - nx * br, by - ny * br); p4 = (ax - nx * ar, ay - ny * ar)
    return (f'M{f(p1[0])} {f(p1[1])}L{f(p2[0])} {f(p2[1])}A{br} {br} 0 0 0 {f(p3[0])} {f(p3[1])}'
            f'L{f(p4[0])} {f(p4[1])}A{ar} {ar} 0 0 0 {f(p1[0])} {f(p1[1])}Z')


def _capsule2(ax, ay, ar, bx, by, br):
    return _capsule(ax, ay, ar, bx, by, br), _capsule(SUIT_W - ax, ay, ar, SUIT_W - bx, by, br)


def suit_figure(acc='#d2ccf7', warn='#f5a033', bg='#060609', w=220, h=440, health=100, uid='s'):
    """Own greybox figure in a standard space suit, front view, arms and legs slightly apart.
    Shaded with gradients for a 3D look. Own drawing, no game artwork."""
    P = lambda d, g: f'<path d="{d}" fill="url(#{uid}{g})"></path>'
    suit, plate = [], []
    # under-suit (dark)
    suit.append(_capsule(60, 30, 6, 60, 40, 6.5))
    for d in _capsule2(49.5, 120, 11.5, 46, 164, 8.6): suit.append(d)       # thighs
    for d in _capsule2(46, 164, 8.6, 43, 206, 6.4): suit.append(d)      # shins
    torso = 'M40 40Q60 36 80 40Q90 42 92 50L88 74Q85 88 83 98L85 114Q72 125 60 125Q48 125 35 114L37 98Q35 88 32 74L28 50Q30 42 40 40Z'
    suit.append(torso)
    for d in _capsule2(33, 50, 8.2, 25, 86, 6.9): suit.append(d)            # upper arms
    for d in _capsule2(25, 86, 6.9, 19.5, 116, 5.9): suit.append(d)         # forearms
    for d in _capsule2(19.5, 116, 6.2, 17.5, 130, 5.4): suit.append(d)      # gloves
    boots = ['M34 203Q43 199 52 203L53.5 221Q53.5 226 48.5 226L34 226Q30 226 31.5 221Z']
    boots.append('M86 203Q77 199 68 203L66.5 221Q66.5 226 71.5 226L86 226Q90 226 88.5 221Z')
    # armour plates (light)
    plate.append('M41 45Q60 40 79 45L77 64Q60 73 43 64Z')                # chest plate
    plate.append('M50 73L70 73L68 97L52 97Z')                             # front panel
    for d in _capsule2(24.5, 91, 5.6, 20.5, 111, 5): plate.append(d)        # forearm guards
    for d in _capsule2(45.6, 174, 6.8, 43.6, 198, 5.4): plate.append(d)       # shin guards
    plate.append('M37 128h11v19a3 3 0 0 1-3 3h-5a3 3 0 0 1-3-3z')       # thigh pouches
    plate.append('M83 128h-11v19a3 3 0 0 0 3 3h5a3 3 0 0 0 3-3z')
    belt = '<rect x="36.5" y="98.5" width="47" height="7" rx="2"></rect>'
    pouches = ('<rect x="33" y="104" width="9" height="12" rx="2"></rect><rect x="78" y="104" width="9" height="12" rx="2"></rect>')
    defs = (f'<defs>'
            f'<linearGradient id="{uid}d" x1="0" y1="0" x2="1" y2="0.25"><stop offset="0" stop-color="#77748f"></stop>'
            f'<stop offset="0.5" stop-color="#4f4d66"></stop><stop offset="1" stop-color="#2a2939"></stop></linearGradient>'
            f'<linearGradient id="{uid}p" x1="0" y1="0" x2="1" y2="0.35"><stop offset="0" stop-color="#e6e3f5"></stop>'
            f'<stop offset="0.45" stop-color="#aeabc6"></stop><stop offset="1" stop-color="#6a6788"></stop></linearGradient>'
            f'<radialGradient id="{uid}h" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="#f1effa"></stop>'
            f'<stop offset="0.55" stop-color="#a9a6c2"></stop><stop offset="1" stop-color="#55536e"></stop></radialGradient>'
            f'<linearGradient id="{uid}v" x1="0" y1="0" x2="0.6" y2="1"><stop offset="0" stop-color="#3b3a55"></stop>'
            f'<stop offset="0.5" stop-color="#14131f"></stop><stop offset="1" stop-color="#0a0a10"></stop></linearGradient>'
            f'<radialGradient id="{uid}g" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#000" stop-opacity="0.7"></stop>'
            f'<stop offset="1" stop-color="#000" stop-opacity="0"></stop></radialGradient>'
            f'</defs>')
    edge = f'stroke="{acc}" stroke-opacity="0.45" stroke-width="0.6" stroke-linejoin="round"'
    body = (f'<ellipse cx="60" cy="228" rx="34" ry="5" fill="url(#{uid}g)"></ellipse>'
            f'<g {edge}>' + ''.join(P(d, 'd') for d in suit) + ''.join(P(d, 'd') for d in boots)
            + ''.join(P(d, 'p') for d in plate)
            + f'<g fill="url(#{uid}p)">{belt}</g><g fill="url(#{uid}d)">{pouches}</g>'
            + f'<ellipse cx="33" cy="49" rx="10" ry="7.5" transform="rotate(-22 33 49)" fill="url(#{uid}p)"></ellipse>'
            + f'<ellipse cx="87" cy="49" rx="10" ry="7.5" transform="rotate(22 87 49)" fill="url(#{uid}p)"></ellipse>'
            + f'<ellipse cx="46" cy="165" rx="8.6" ry="8.6" fill="url(#{uid}p)"></ellipse>'
            + f'<ellipse cx="74" cy="165" rx="8.6" ry="8.6" fill="url(#{uid}p)"></ellipse>'
            + f'<path d="M44 33Q60 41 76 33L78 41Q60 49 42 41Z" fill="url(#{uid}p)"></path>'      # collar
            + f'<circle cx="60" cy="19" r="16" fill="url(#{uid}h)"></circle>'                     # helmet
            + f'<path d="M47.5 14Q60 6 72.5 14L71.5 24Q60 31 48.5 24Z" fill="url(#{uid}v)"></path>'  # visor
            + '</g>'
            + f'<rect x="55" y="99.5" width="10" height="5" rx="1" fill="#2a2939"></rect>'      # buckle
            + f'<path d="M51 12.5Q56 9.5 61 9.5" fill="none" stroke="#ffffff" stroke-opacity="0.55" stroke-width="1.2" stroke-linecap="round"></path>'
            + f'<path d="M60 48v14M60 75v20" stroke="#3a3850" stroke-width="0.7" stroke-opacity="0.8"></path>')
    heart = (f'<g style="transform-origin: 67px 54px; transform-box: view-box; animation: beat 0.77s ease-out infinite">'
             f'<path d="M67 59s-4-2.6-4-5.6a2.2 2.2 0 0 1 4-1.3 2.2 2.2 0 0 1 4 1.3c0 3-4 5.6-4 5.6z" fill="{warn}"></path></g>')
    return (f'<svg role="img" aria-label="Suit, health {health} %" viewBox="0 0 120 236" width="{w}" height="{h}" style="flex: none">'
            f'{defs}{body}{heart}</svg>')


def ecg(w=470, h=96):
    """Own ECG trace: three beats, a bright segment runs along it."""
    t = T
    beat = 'l40 0 6 -6 6 6 12 0 4 8 7 -62 7 70 5 -16 14 0 9 -10 9 10 22 0'
    seg = 157
    d = 'M0 60 ' + ' '.join([beat] * 3)
    total = seg * 3
    return (f'<svg aria-hidden="true" viewBox="0 0 {total} 96" preserveAspectRatio="none" width="100%" height="{h}" style="display: block">'
            f'<path d="M0 60H{total}" stroke="{t["line"]}" stroke-width="1" stroke-dasharray="2 6" vector-effect="non-scaling-stroke"></path>'
            f'<path d="{d}" fill="none" stroke="{t["acc"]}" stroke-opacity="0.28" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></path>'
            f'<path d="{d}" pathLength="1000" fill="none" stroke="{t["acc"]}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" '
            f'stroke-dasharray="260 740" vector-effect="non-scaling-stroke" style="animation: ecgrun 2.31s linear infinite"></path></svg>')


def vcell(ic, label, val, unit='', pct=None, color=None, right=False):
    """One status value with its symbol; optional bar for levels in percent. right=True mirrors it (symbol on the right)."""
    t = T
    u = f'<span style="font-size: 16px; font-weight: 500; color: {t["dim"]}; margin-left: 4px">{unit}</span>' if unit else ''
    b = (f'<div style="align-self: stretch; height: 8px; margin-top: 6px; background: {t["raised"]}; border: 1px solid {t["line"]}; overflow: hidden">'
         f'<div style="width: {pct}%; height: 100%; background: {color or t["acc"]}"></div></div>') if pct is not None else ''
    rd, ra = ('row-reverse', 'flex-end') if right else ('row', 'flex-start')
    return (f'<div style="display: flex; flex-direction: {rd}; gap: 10px; align-items: flex-start; min-width: 0">{icon(ic, 32, color or t["acc"])}'
            f'<div style="display: flex; flex-direction: column; align-items: {ra}; gap: 3px; min-width: 0; flex: 1">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.04em; color: {t["dim"]}; white-space: nowrap">{label}</span>'
            f'<span style="font-size: 26px; font-weight: 600; line-height: 1; color: {color or t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">{val}{u}</span>{b}</div></div>')


def suit_render(h=444):
    """Player in a flight suit: Blender render (design/figure/). Body and face: Blender Studio's CC0 Human Base
    Meshes; the suit is our own design (accepted by Martin 2026-12-22). The heart pulses on the chest display."""
    import base64
    t = T
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'suit-front.webp')
    data = base64.b64encode(open(src, 'rb').read()).decode()
    w = round(h * 459 / 888)  # size of assets/suit-front.webp
    heart = (f'<svg aria-hidden="true" viewBox="0 0 12 12" width="18" height="18" style="position: absolute; left: {round(w * 0.594) - 9}px; top: {round(h * 0.236) - 8}px; '
             f'transform-origin: 50% 50%; animation: beat 0.77s ease-out infinite">'
             f'<path d="M6 11S1 7.8 1 4.3A2.6 2.6 0 0 1 6 3a2.6 2.6 0 0 1 5 1.3C11 7.8 6 11 6 11z" fill="{t["warn"]}"></path></svg>')
    return (f'<div style="position: relative; width: {w}px; height: {h}px; flex: none">'
            f'<img src="data:image/webp;base64,{data}" alt="Player suit, health 100 %" width="{w}" height="{h}" style="display: block">{heart}</div>')


def vitals_panel():
    """Martin, 2026-12-21: health, ECG and heart rate in one row at the top; the suit figure in the middle
    of the tile with the values at its sides (left: the body, right: the surroundings)."""
    t = T
    top = (f'<div style="display: flex; align-items: center; gap: 16px; height: 98px; flex: none">'
           f'<div style="display: flex; flex-direction: column; gap: 4px; flex: none; font-size: 30px; line-height: 1">'
           f'<span style="font-weight: 600; color: {t["dim"]}">HEALTH</span>'
           f'<span style="font-weight: 700; color: {t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">100'
           f'<span style="color: {t["dim"]}; margin-left: 10px">%</span></span></div>'
           f'<div style="flex: 1; min-width: 0; border: 1px solid {t["line"]}; background: {t["bg"]}; padding: 4px 0">{ecg(h=88)}</div>'
           f'<div style="display: flex; flex-direction: column; gap: 4px; align-items: flex-end; flex: none">'
           f'<span style="display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">{icon("heart", 24, t["warn"])}HEART RATE</span>'
           f'<span style="font-size: 56px; font-weight: 700; line-height: 0.85; color: {t["txt"]}; font-variant-numeric: tabular-nums">78'
           f'<span style="font-size: 18px; font-weight: 500; color: {t["dim"]}; margin-left: 8px">bpm</span></span></div></div>')
    col = 'width: 236px; flex: none; display: flex; flex-direction: column; justify-content: center; gap: 22px'
    body = (f'<div style="{col}">{vcell("oxygen", "OXYGEN", "98", "%", 98)}{vcell("hunger", "HUNGER", "72", "%", 72)}'
            f'{vcell("thirst", "THIRST", "64", "%", 64)}{vcell("bodytemp", "BODY TEMP", "37.0", "°C")}{vcell("intox", "INTOXICATION", "0", "%")}</div>')
    env = (f'<div style="{col}">{vcell("exttemp", "EXT TEMP", "−12", "°C", right=True)}{vcell("gravity", "GRAVITY", "1.0", "G", right=True)}'
           f'{vcell("pressure", "PRESSURE", "1.0", "atm", right=True)}{vcell("radiation", "RADIATION", "0.0", right=True)}</div>')
    figure = (f'<div style="flex: 1; min-width: 0; display: flex; align-items: center; justify-content: center">'
              f'{suit_render()}</div>')
    return f'{top}<div style="flex: 1; min-height: 0; display: flex; gap: 8px">{body}{figure}{env}</div>'


EMOTE_PAGES = [  # all 34 emotes of the official action list, most used first, 9 per page
    ['WAVE', 'SALUTE', 'CHEER', 'AGREE', 'DISAGREE', 'CLAP', 'POINT', 'BOW', 'GREET'],
    ['COME', 'WAIT', 'ATTENTION', 'AT EASE', 'LAUGH', 'DANCE', 'SIT', 'WHISTLE', 'FLEX'],
]


def foot_right():
    t = T
    wallet = panel('', f'<div style="flex: 1; min-height: 0; display: flex; align-items: center; justify-content: space-between; gap: 16px">'
                       f'{stat("BALANCE", "184,250", "aUEC", 32)}{stat("CRIMESTAT", "0", "", 32)}</div>', 'height: 110px; flex: none')
    contract = panel('TRACKED CONTRACT', f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: center">'
                                         f'{lines([("TITLE", "[CONTRACT TITLE FROM GAME]")])}</div>', 'height: 158px; flex: none')
    return (f'<div style="width: 456px; flex: none; display: flex; flex-direction: column; gap: 12px; min-height: 0">'
            + location_panel('flex: 1', False) + wallet + contract + '</div>')


def foot_frame(left):
    t = T
    return a_frame('ON FOOT', left, panel('VITALS', vitals_panel(), 'flex: 1', chip('AIR BREATHABLE', t['ok'])), foot_right(), a_quiet(), None,
                   who=('ON FOOT', '[PLAYER NAME]'))


def layout_a_foot():
    left = panel('PERSONAL CONTROLS', ctl([
        ('MOBIGLAS', 'TAP', False, 'press'), ('HELMET', 'TAP', False, 'press'), ('FLASHLIGHT', 'TAP', False, 'press'),
        ('STARMAP', 'TAP', False, 'press'), ('INVENTORY', 'TAP', False, 'press'), ('VISOR WIPE', 'TAP', False, 'press'),
        ('PUSH TO TALK', 'HOLD', False, 'press'), ('LAST EMOTE', 'WAVE', False, 'press'), ('EMOTES', 'OPEN', False, 'press')]), 'width: 568px; flex: none')
    return foot_frame(left)


def layout_a_foot_emotes():
    """Emote picker: tapping EMOTES swaps the personal controls for pages of emotes until one is chosen."""
    t = T
    tiles = ''.join(tog(n, 'TAP', kind='press') for n in EMOTE_PAGES[0])
    nav = (tog('◀ PAGE', '4 / 4', kind='press', size='s') + tog('CLOSE', 'BACK', kind='press', size='s')
           + tog('PAGE ▶', '2 / 4', kind='press', size='s'))
    inner = (f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 10px">{grid(3, 3, tiles)}'
             f'<div style="height: 96px; flex: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px">{nav}</div></div>')
    left = panel('EMOTES', inner, 'width: 568px; flex: none', chip('PAGE 1 / 4', t['acc']))
    return foot_frame(left)


def cap(text):
    t = T
    return f'<span style="font-size: 16px; line-height: 1.25; color: {t["dim"]}">{text}</span>'


def capped(tile, text, h=40):
    return (f'<div style="display: flex; flex-direction: column; gap: 6px; min-width: 0; min-height: 0">'
            f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column">{tile}</div><div style="height: {h}px; flex: none">{cap(text)}</div></div>')


def conn(dot, title, subt, text):
    t = T
    return (f'<div style="display: flex; flex-direction: column; gap: 4px">'
            f'<div style="display: flex; align-items: center; gap: 8px; align-self: flex-start; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; padding: 0 12px; height: 44px; box-sizing: border-box">'
            f'<span aria-hidden="true" style="width: 10px; height: 10px; border-radius: 50%; background: {dot}"></span>'
            f'<span style="font-size: 17px; font-weight: 700; letter-spacing: 0.08em; color: {t["txt"]}; white-space: nowrap">{title}</span>'
            f'<span style="font-size: 16px; font-weight: 500; color: {t["dim"]}; white-space: nowrap">{subt}</span></div>{cap(text)}</div>')


def layout_states():
    t = T
    fill = 'style="flex: 1"'
    f1 = 'flex: 1'
    c1 = grid(2, 3, ''.join([
        capped(tog('LANDING GEAR', 'UP', False, style=f1), 'Off. The state comes from telemetry.'),
        capped(tog('LIGHTS', 'ON', True, style=f1), 'On. Confirmed by telemetry.'),
        capped(rawtile('LANDING GEAR', 'SENT', bcol=t['acc'], bst='dashed', stc=t['txt'], ledc=t['line'], style=f1), 'Tap sent. Waiting for the game to confirm.'),
        capped(rawtile('LANDING GEAR', 'BLOCKED', bcol=t['warn'], stc=t['warn'], ledc=t['line'], style=f1), 'Game refused: menu open or pilot incapacitated.'),
        capped(rawtile('LANDING GEAR', 'TOO FAST', stc=t['warn'], ledc=t['line'], style=f1), 'Same action within 200 ms. Tap again.'),
        capped(rawtile('TRANSFORM', 'N/A', bst='dashed', labc=t['dim'], style=f1), 'The game does not offer this action now.'),
    ]), 12)
    prog = (f'<span aria-hidden="true" style="align-self: stretch; height: 8px; border-radius: {t["r"]}; background: {t["line"]}; overflow: hidden">'
            f'<span style="display: block; width: 60%; height: 100%; background: {t["crit"]}"></span></span>')
    c2 = grid(2, 3, ''.join([
        capped(tog('ATC REQUEST', 'TAP', kind='press', style=f1), 'Momentary. One tap sends one action.'),
        capped(rawtile('ATC REQUEST', 'SENT', bcol=t['ok'], stc=t['ok'], style=f1), 'Accepted by the game. Shown for 1 s.'),
        capped(tog('QUANTUM', 'ENGAGE', kind='go', style=f1), 'Primary action, ready to use.'),
        capped(tog('LANDING GEAR', 'UP', False, tag='SUGGESTED', style=f1), 'Suggested by an alert rule. Still needs a tap.'),
        capped(tog('EJECT', 'HOLD 2 s', kind='hold', style=f1), 'Dangerous. Needs a hold to confirm.'),
        capped(rawtile('EJECT', 'HOLDING', bcol=t['crit'], bwid='3px', stc=t['crit'], extra=prog, style=f1), 'Hold in progress. Release to cancel.'),
    ]), 12)
    def row(left, text):
        return (f'<div style="flex: 1; min-height: 0; display: flex; align-items: center; gap: 16px">'
                f'<div style="width: 210px; flex: none">{left}</div><div style="flex: 1; min-width: 0">{cap(text)}</div></div>')
    stale = (f'<div style="display: flex; flex-direction: column; gap: 6px; align-items: flex-start">{stat("SPEED", "187", "m/s", 40, t["dim"])}{chip("STALE 6 s", t["warn"])}</div>')
    c3 = ''.join([
        row(stat('SPEED', '187', 'm/s', 40), 'Live value.'),
        row(stat('RADAR ALT', '180', 'm', 40, t['warn']), 'Caution range. Value and lamp change together.'),
        row(stat('ALTITUDE', '—', '', 40, t['dim']), 'No data. The game does not send this field now.'),
        row(stale, 'Stale. Last value, no update for more than 5 s.'),
        row(bar('HYDROGEN', 64), 'Normal level.'),
        row(bar('HYDROGEN', 12, t['crit']), 'Low level. Bar and number, never colour alone.'),
    ])
    lampcaps = ''.join(f'<span style="flex: 1; text-align: center; font-size: 16px; color: {t["dim"]}">{x}</span>' for x in ['Nominal', 'Off', 'Minor', 'Major'])
    c4 = (f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 8px">'
          + conn(t['ok'], 'LIVE', '20 Hz', 'Frames are arriving.')
          + conn(t['warn'], 'STALE', '6 s', 'No frame for more than 5 s. Values are dimmed.')
          + conn(t['crit'], 'OFFLINE', 'retrying', 'Game not running or telemetry is off.')
          + conn(t['crit'], 'PASSPHRASE REJECTED', '', 'Enter the new passphrase in Setup.')
          + conn(t['warn'], 'DISPLAY ONLY', 'actions off', 'Actions are disabled in the game options.')
          + f'<div style="display: flex; flex-direction: column; gap: 6px"><div style="display: flex; gap: 8px">{lamp("PWR", "nominal")}{lamp("WPN", "off")}{lamp("SHLD", "minor")}{lamp("HIT", "major")}</div>'
          + f'<div style="display: flex; gap: 8px">{lampcaps}</div></div></div>')
    header = (f'<header style="height: 64px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 20px; padding: 0 16px; '
              f'background: {t["panel"]}; border-bottom: {t["bw"]} solid {t["line"]}">{brand()}'
              f'<span style="font-size: 22px; font-weight: 600; letter-spacing: 0.06em; color: {t["txt"]}">STATES · how controls, values and the connection look</span></header>')
    main = (f'<main style="flex: 1; min-height: 0; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; padding: 12px">'
            + panel('TOGGLE CONTROLS', c1) + panel('MOMENTARY AND HOLD', c2) + panel('DATA VALUES', c3) + panel('CONNECTION AND LAMPS', c4) + '</main>')
    return root(header + main)


def mfd(title, num, content, active):
    t = T
    keys = ''.join(plainbtn(k, 64, 18, active=(k == active), style='flex: 1; padding: 0; min-width: 0') for k in ['FLT', 'CTRL', 'SYS', 'QT', 'SCAN', 'COMM'])
    return (f'<section style="flex: 1; min-width: 0; background: {t["panel"]}; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; display: flex; flex-direction: column">'
            f'<div style="height: 46px; flex: none; box-sizing: border-box; padding: 0 14px; display: flex; flex-direction: column; justify-content: center; border-bottom: 1px solid {t["line"]}">'
            f'{phead(title, f"""<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}; white-space: nowrap">MFD {num}</span>""")}</div>'
            f'<div style="flex: 1; min-height: 0; padding: 14px; display: flex; flex-direction: column; gap: 12px">{content}</div>'
            f'<div style="height: 84px; flex: none; box-sizing: border-box; padding: 10px; display: flex; gap: 6px; border-top: 1px solid {t["line"]}; background: {t["bg"]}">{keys}</div></section>')


def sub(text, right=''):
    t = T
    return (f'<div style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex: none">'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}">{text}</span>{right}</div>')


def layout_b():
    t = T
    alert = (f'<div role="status" style="width: 500px; height: 52px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {t["raised"]}; '
             f'border: 2px solid {t["warn"]}; border-radius: {t["r"]}; padding: 0 5px 0 12px">{tri(26)}'
             f'<span style="flex: 1; min-width: 0; font-size: 18px; font-weight: 700; color: {t["warn"]}; white-space: nowrap">RADAR ALT 180 m · GEAR UP</span>'
             f'<button type="button" style="font-family: inherit; height: 40px; padding: 0 16px; background: {t["warn"]}; color: {DARK}; border: 0; border-radius: {t["br"]}; '
             f'font-size: 19px; font-weight: 700; letter-spacing: 0.04em; white-space: nowrap; cursor: pointer">DEPLOY GEAR</button></div>')
    header = (f'<header style="height: 72px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 16px; padding: 0 16px; '
              f'background: {t["panel"]}; border-bottom: {t["bw"]} solid {t["line"]}">{brand(True)}{shipblock()}'
              f'<div aria-label="Annunciators" style="flex: 1; min-width: 0; display: flex; gap: 6px">{lamps(48, 17)}</div>{alert}{live()}</header>')
    m1 = (f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 10px">'
          f'<div style="display: flex; align-items: flex-end; justify-content: space-between; gap: 16px">{speed(112)}{seg(112, 68, 28)}</div>'
          f'{tape(247, 760, 64, 590)}'
          f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px">{stat("ALTITUDE", "2,340", "m", 36)}{stat("RADAR ALT", "180", "m", 36, t["warn"])}{stat("VERT SPEED", "+12", "m/s", 36)}</div>'
          f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px">{bar("HYDROGEN FUEL", 64)}{bar("QUANTUM FUEL", 81)}</div></div>')
    m2 = grid(3, 3, ''.join(tog(l, s, on) for l, s, on in CTRL9))
    m3 = (sub('SHIELDS', chip('79 %', t['txt']))
          + f'<div style="display: flex; align-items: center; gap: 20px; flex: none">{shield(156)}{shield_list(30)}</div>'
          + sub('POWER') + f'<div style="height: 76px; flex: none; display: flex">{power_row()}</div>'
          + sub('QUANTUM', chip('CALIBRATED', t['ok'])) + f'<div style="flex: 1; min-height: 0; display: flex">{qt_row(150)}</div>')
    main = (f'<main style="flex: 1; min-height: 0; display: flex; gap: 10px; padding: 10px">{mfd("FLIGHT", 1, m1, "FLT")}{mfd("CONTROLS", 2, m2, "CTRL")}{mfd("SYSTEMS", 3, m3, "SYS")}</main>')
    return root(header + main)


def layout_c():
    t = T
    def box(inner):
        return (f'<div style="flex: 1; min-width: 0; box-sizing: border-box; background: {t["panel"]}; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; '
                f'padding: 12px 14px; display: flex; flex-direction: column; justify-content: center">{inner}</div>')
    reads = ''.join(box(s) for s in [stat('SPEED', '187', 'm/s', 42), stat('MODE', 'SCM', '', 42, t['acc']), stat('ALTITUDE', '2,340', 'm', 42),
                                     stat('HYDROGEN', '64', '%', 42), stat('QUANTUM', '81', '%', 42), stat('SHIELDS', '79', '%', 42)])
    lampgrid = (f'<div aria-label="Annunciators" style="width: 420px; flex: none; display: flex; flex-direction: column; gap: 8px; justify-content: center">'
                f'<div style="display: flex; gap: 8px">{lamps(48, 18, LAMPS[:5])}</div><div style="display: flex; gap: 8px">{lamps(48, 18, LAMPS[5:])}</div></div>')
    header = (f'<header style="height: 128px; flex: none; box-sizing: border-box; display: flex; align-items: stretch; gap: 12px; padding: 12px">'
              f'<div style="width: 300px; flex: none; display: flex; flex-direction: column; justify-content: space-between">{brand()}{shipblock(19)}</div>'
              f'{reads}{lampgrid}'
              f'<div style="flex: none; display: flex; flex-direction: column; justify-content: space-between">{live()}{plainbtn("SETUP")}</div></header>')
    cats = ''.join(plainbtn(c, 0, 19, active=(c == 'FLIGHT'), style='flex: 1; height: auto; text-align: left') for c in ['FLIGHT', 'POWER', 'QUANTUM', 'SHIP', 'MINING', 'SCAN', 'COMMS'])
    rail = f'<nav aria-label="Control groups" style="width: 196px; flex: none; display: flex; flex-direction: column; gap: 8px">{cats}</nav>'
    tiles = [
        tog('LANDING GEAR', 'UP', False, size='l', tag='SUGGESTED · ALT 180 m'), tog('VTOL', 'OFF', False, size='l'), tog('LIGHTS', 'ON', True, size='l'),
        tog('MASTER MODE NAV', 'OFF', False, size='l'), tog('MASTER MODE SCM', 'ON', True, size='l'), tog('QUANTUM', 'ENGAGE', kind='go', size='l'),
        tog('COUPLED', 'ON', True, size='l'), tog('G-SAFE', 'ON', True, size='l'), tog('ESP', 'ON', True, size='l'),
        tog('SPEED LIMITER', 'ON', True, size='l'), tog('LIMIT −', 'TAP', kind='press', size='l'), tog('LIMIT +', 'TAP', kind='press', size='l'),
        tog('GRAVITY COMP', 'ON', True, size='l'), tog('PROX ASSIST', 'ON', True, size='l'), tog('ATC REQUEST', 'TAP', kind='press', size='l'),
        tog('FLIGHT READY', 'TAP', kind='press', size='l'), tog('RADAR PING', 'HOLD', kind='press', size='l'), tog('EJECT', 'HOLD 2 s', kind='hold', size='l'),
    ]
    main = (f'<main style="flex: 1; min-height: 0; display: flex; gap: 12px; padding: 0 12px 12px">{rail}{grid(6, 3, "".join(tiles), 12)}</main>')
    return root(header + main)


def layout_icons():
    t = T
    cells = []
    for key, name in ICON_NAMES:
        cells.append(
            f'<div style="background: {t["panel"]}; border: {t["bw"]} solid {t["line"]}; border-radius: {t["r"]}; display: flex; flex-direction: column; '
            f'align-items: center; justify-content: center; gap: 8px; min-width: 0; min-height: 0">'
            f'<div style="display: flex; align-items: flex-end; gap: 14px">{icon(key, 56, t["txt"])}{icon(key, 32, t["acc"])}</div>'
            f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0; color: {t["txt"]}; white-space: nowrap">{name}</span></div>')
    header = (f'<header style="height: 64px; flex: none; box-sizing: border-box; display: flex; align-items: center; gap: 20px; padding: 0 16px; '
              f'background: {t["panel"]}; border-bottom: {t["bw"]} solid {t["line"]}">{brand()}'
              f'<span style="font-size: 22px; font-weight: 600; letter-spacing: 0.06em; color: {t["txt"]}">ICON SET · own drawings · 24 px grid, 2 px stroke · shown at 56 px and at button size (32 px)</span></header>')
    main = (f'<main style="flex: 1; min-height: 0; display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); grid-template-rows: repeat(5, minmax(0, 1fr)); gap: 10px; padding: 12px">'
            + ''.join(cells) + '</main>')
    return root(header + main)


# ---------------------------------------------------------------- setup pages
def lab(text):
    t = T
    return f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.1em; color: {t["dim"]}; white-space: nowrap">{text}</span>'


def para(text, fs=17, color=None):
    t = T
    return f'<p style="margin: 0; font-size: {fs}px; line-height: 1.35; color: {color or t["dim"]}">{text}</p>'


def fld(label, ctrl, style=''):
    return f'<div style="display: flex; flex-direction: column; gap: 6px; min-width: 0; {style}">{lab(label)}{ctrl}</div>'


def sel(text, style='', fs=20, chev=True):
    t = T
    ch = (f'<svg aria-hidden="true" viewBox="0 0 20 20" width="20" height="20" style="flex: none"><path d="M5 8l5 5 5-5" fill="none" stroke="{t["dim"]}" stroke-width="2"></path></svg>' if chev else '')
    return (f'<button type="button" style="font-family: inherit; height: 66px; box-sizing: border-box; padding: 0 14px; display: flex; align-items: center; justify-content: space-between; gap: 8px; '
            f'{box(t["raised"], t["line"], c=8)} color: {t["txt"]}; font-size: {fs}px; font-weight: 600; letter-spacing: 0.03em; white-space: nowrap; cursor: pointer; text-align: left; min-width: 0; {style}">'
            f'<span style="min-width: 0; overflow: hidden; text-overflow: ellipsis">{text}</span>{ch}</button>')


def stepper(val, style=''):
    t = T
    b = (f'font-family: inherit; width: 64px; flex: none; background: {t["raised"]}; color: {t["txt"]}; border: 0; font-size: 30px; font-weight: 600; line-height: 1; cursor: pointer')
    return (f'<div style="display: flex; align-items: stretch; height: 66px; box-sizing: border-box; border: 1px solid {t["line"]}; {style}">'
            f'<button type="button" aria-label="Decrease" style="{b}; border-right: 1px solid {t["line"]}">−</button>'
            f'<span style="flex: 1; min-width: 0; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 600; color: {t["txt"]}; font-variant-numeric: tabular-nums; white-space: nowrap">{val}</span>'
            f'<button type="button" aria-label="Increase" style="{b}; border-left: 1px solid {t["line"]}">+</button></div>')


def segs(opts, active, style='', fs=20):
    t = T
    out = []
    for o in opts:
        on = o == active
        look = f'{box(t["acc"], t["acc"], c=8)} color: {t["acctxt"]}' if on else f'{box(t["raised"], t["line"], c=8)} color: {t["dim"]}'
        out.append(f'<button type="button"{" aria-pressed=\"true\"" if on else ""} style="font-family: inherit; flex: 1; min-width: 0; height: 66px; box-sizing: border-box; padding: 0 8px; {look}; '
                   f'font-size: {fs}px; font-weight: 700; letter-spacing: 0.05em; white-space: nowrap; cursor: pointer">{o}</button>')
    return f'<div style="display: flex; gap: 8px; min-width: 0; {style}">{"".join(out)}</div>'


def btn(label, kind='plain', style='', h=66, fs=19):
    t = T
    if kind == 'go':
        look = f'{box(t["acc"], t["acc"], c=8)} color: {t["acctxt"]}'
    elif kind == 'danger':
        look = f'{box("transparent", t["crit"], c=8)} color: {t["crit"]}'
    else:
        look = f'{box("transparent", t["line"], c=8)} color: {t["txt"]}'
    return (f'<button type="button" style="font-family: inherit; height: {h}px; box-sizing: border-box; padding: 0 20px; {look}; font-size: {fs}px; font-weight: 700; '
            f'letter-spacing: 0.08em; white-space: nowrap; cursor: pointer; {style}">{label}</button>')


SETUP_SECTIONS = ['ALERT RULES', 'CONNECTION', 'DISPLAY', 'ABOUT']


def setup_frame(section, content, alert=''):
    t = T
    rail = ''.join(
        f'<button type="button"{" aria-current=\"page\"" if n == section else ""} style="font-family: inherit; height: 76px; box-sizing: border-box; padding: 0 16px; text-align: left; '
        f'{box(t["acc"], t["acc"], c=8) if n == section else box("transparent", t["line"], c=8)} color: {t["acctxt"] if n == section else t["txt"]}; '
        f'font-size: 20px; font-weight: 700; letter-spacing: 0.08em; white-space: nowrap; cursor: pointer">{n}</button>' for n in SETUP_SECTIONS)
    nav = (f'<nav aria-label="Setup sections" style="width: 232px; flex: none; display: flex; flex-direction: column; gap: 10px">{rail}'
           f'<span style="flex: 1"></span>{btn("BACK TO FLIGHT", h=66, fs=17, style="padding: 0 12px")}</nav>')
    fst = 'height: 92px; flex: none; box-sizing: border-box; display: flex; gap: 12px; padding: 12px; align-items: stretch'
    if alert:
        grp = 'width: 452px; flex: none; display: flex; gap: 8px'
        footer = (f'<footer style="{fst}"><div aria-label="Annunciators, first group" style="{grp}">{lamps(68, 20, CALM[:5])}</div>{alert}'
                  f'<div aria-label="Annunciators, second group" style="{grp}">{lamps(68, 20, CALM[5:])}</div></footer>')
    else:
        footer = f'<footer style="{fst}"><div aria-label="Annunciators" style="flex: 1; min-width: 0; display: flex; gap: 8px">{lamps(68, 23, CALM)}</div></footer>'
    main = f'<main style="flex: 1; min-height: 0; display: flex; gap: 12px; padding: 12px 12px 0">{nav}{content}</main>'
    return root(a_header('', setup=True) + main + footer)


def rule_row(name, summary, sev, action, on=True, selected=False):
    t = T
    sevc = t['crit'] if sev == 'MAJOR' else t['warn']
    bg = t.get('raised_on', t['raised']) if selected else 'transparent'
    bcol = t['acc'] if selected else t['line']
    state = (f'<span style="width: 64px; height: 48px; flex: none; box-sizing: border-box; display: flex; align-items: center; justify-content: center; '
             f'border: 1px solid {t["acc"] if on else t["line"]}; font-size: 18px; font-weight: 700; letter-spacing: 0.06em; color: {t["txt"] if on else t["dim"]}">{"ON" if on else "OFF"}</span>')
    act = (f'<span style="font-size: 16px; font-weight: 700; letter-spacing: 0.04em; color: {t["txt"]}; white-space: nowrap">→ {action}</span>' if action
           else f'<span style="font-size: 16px; font-weight: 600; letter-spacing: 0.04em; color: {t["dim"]}; white-space: nowrap">ALERT ONLY</span>')
    return (f'<button type="button"{" aria-current=\"true\"" if selected else ""} style="font-family: inherit; height: 72px; box-sizing: border-box; padding: 0 12px; display: flex; align-items: center; gap: 12px; text-align: left; '
            f'background: {bg}; border: {"2px" if selected else "1px"} solid {bcol}; color: {t["txt"]}; cursor: pointer; min-width: 0">{state}'
            f'<span style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px">'
            f'<span style="font-size: 19px; font-weight: 700; letter-spacing: 0.05em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{name}</span>'
            f'<span style="font-size: 16px; color: {t["dim"]}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{summary}</span></span>'
            f'<span style="display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex: none">{chip(sev, sevc)}{act}</span></button>')


def layout_setup_rules():
    t = T
    rows = (rule_row('GEAR UP NEAR GROUND', 'Radar alt below 200 m and landing gear up', 'MINOR', 'DEPLOY GEAR', True, True)
            + rule_row('SHIELD FACE LOW', 'Any shield face below 40 %', 'MINOR', '')
            + rule_row('HYDROGEN LOW', 'Hydrogen fuel below 15 %', 'MAJOR', '')
            + rule_row('QUANTUM READY', 'Quantum drive calibrated in NAV mode', 'MINOR', 'ENGAGE', False)
            + rule_row('OXYGEN LOW', 'On foot and oxygen below 20 %', 'MAJOR', ''))
    lst = panel('RULES', f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 8px">{rows}<span style="flex: 1"></span>'
                         f'<div style="display: flex; gap: 10px">{btn("+ NEW RULE", style="flex: 1")}{btn("DEFAULTS", style="flex: none")}</div></div>',
                'width: 600px; flex: none', chip('4 OF 5 ON', t['txt']))
    c1 = 'display: flex; gap: 8px'
    left = (f'<div style="width: 530px; flex: none; display: flex; flex-direction: column; gap: 12px">'
            f'{fld("NAME", sel("GEAR UP NEAR GROUND", chev=False))}'
            f'{fld("WHEN · all conditions are true", f"""<div style="display: flex; flex-direction: column; gap: 8px">
<div style="{c1}">{sel("RADAR ALT", "flex: 1", fs=19)}{sel("&lt;", "width: 100px; flex: none")}{stepper("200 m", "width: 206px; flex: none")}</div>
<div style="{c1}">{sel("LANDING GEAR", "flex: 1", fs=19)}{sel("IS", "width: 100px; flex: none")}{sel("UP", "width: 206px; flex: none")}</div>
<button type="button" style="font-family: inherit; height: 66px; box-sizing: border-box; background: transparent; border: 1px dashed {t["line"]}; color: {t["dim"]}; font-size: 18px; font-weight: 700; letter-spacing: 0.08em; cursor: pointer">+ ADD CONDITION</button></div>""")}</div>')
    sig = (f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px">'
           f'{segs(["SOUND"], "SOUND")}{segs(["VIBRATE"], "")}{segs(["SWITCH PAGE"], "", fs=17)}</div>')
    right = (f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px">'
             f'<div style="display: flex; gap: 16px">{fld("SEVERITY", segs(["MINOR", "MAJOR"], "MINOR"), "flex: 1")}{fld("TRUE FOR AT LEAST", stepper("1.0 s"), "width: 200px; flex: none")}</div>'
             f'{fld("ALSO SIGNAL WITH", sig)}'
             f'{fld("SUGGESTED ACTION · NEVER AUTOMATIC", sel("DEPLOY GEAR"))}'
             f'<div style="display: flex; gap: 16px">{fld("SHOW AGAIN AFTER", stepper("30 s"), "width: 200px; flex: none")}{fld("ACTIVE ON", sel("ALL SHIP PAGES", fs=18), "flex: 1")}</div></div>')
    buttons = (f'<div style="display: flex; gap: 10px; flex: none">{btn("TEST")}{btn("DUPLICATE")}<span style="flex: 1"></span>'
               f'{btn("DELETE · HOLD 2 s", "danger")}{btn("SAVE", "go", "min-width: 200px")}</div>')
    editor = panel('RULE EDITOR', f'<div style="flex: 1; min-height: 0; display: flex; gap: 24px">{left}{right}</div>{buttons}', 'flex: 1', chip('UNSAVED CHANGES', t['warn']))
    return setup_frame('ALERT RULES', lst + editor,
                       a_alert('TEST · RADAR ALT 180 m · LANDING GEAR UP', 'Preview of this rule. Nothing is sent to the game.', 'DEPLOY GEAR'))


def dev_row(name, sub, perm, okc, local=False):
    t = T
    tail = (f'<span style="width: 124px; flex: none; text-align: center; font-size: 16px; font-weight: 700; letter-spacing: 0.08em; color: {t["dim"]}">THIS PC</span>' if local
            else btn('REVOKE', 'danger', 'width: 124px; flex: none; padding: 0', fs=17))
    return (f'<div style="display: flex; align-items: center; gap: 10px; min-width: 0; padding: 10px 0; border-top: 1px solid {t["line"]}">'
            f'<span aria-hidden="true" style="width: 10px; height: 10px; border-radius: 50%; flex: none; background: {okc}"></span>'
            f'<span style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px">'
            f'<span style="font-size: 20px; font-weight: 700; letter-spacing: 0.05em; color: {t["txt"]}; white-space: nowrap">{name}</span>'
            f'<span style="font-size: 16px; color: {t["dim"]}; white-space: nowrap">{sub}</span></span>'
            f'{sel(perm, "width: 172px; flex: none", fs=16)}{tail}</div>')


def layout_setup_connection():
    t = T
    two = 'display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 16px'
    game = panel('GAME CONNECTION', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="{two}">{lines([("ADDRESS", "127.0.0.1 : 2942"), ("GAME SETTING", "Local only"), ("STREAM", "20 Hz · 0.05 s ago"), ("GAME BUILD AND SDK", "[BUILD] · match")])}</div>'
        f'{fld("PASSPHRASE · in Windows Credential Manager", f"""<div style="display: flex; gap: 8px">{sel("● ● ● ● ● ● ● ● ● ●", "flex: 1", chev=False)}{btn("CHANGE")}</div>""")}'
        f'{fld("SEND ACTIONS TO THE GAME", segs(["ON", "DISPLAY ONLY"], "ON"))}'
        f'<div style="display: flex; gap: 10px">{btn("RECONNECT", style="flex: 1")}{btn("CONNECTION TEST", style="flex: 1")}</div></div>'),
        'width: 520px; flex: none', chip('LIVE', t['ok']))
    qr = (f'<div style="width: 190px; height: 190px; flex: none; box-sizing: border-box; border: 1px dashed {t["line"]}; display: flex; align-items: center; justify-content: center; text-align: center; '
          f'font-size: 16px; font-weight: 600; letter-spacing: 0.08em; color: {t["dim"]}; line-height: 1.4">QR CODE<br>FOR PAIRING</div>')
    server = panel('DEVICE SERVER · TABLETS', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; gap: 16px">{fld("SERVER", segs(["OFF", "ON"], "ON"), "width: 170px; flex: none")}{fld("NETWORK", sel("Ethernet · [PC ADDRESS]", fs=18), "flex: 1")}</div>'
        f'<div style="display: flex; gap: 16px; align-items: stretch">{qr}'
        f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 8px">'
        f'{stat("PAIRING CODE", "482 913", "", 44)}{stat("VALID FOR", "1:48", "min", 26)}{btn("NEW CODE")}</div></div>'
        f'{para("Scan the code with the tablet, or open the address and type the code. The game passphrase never leaves this PC.")}</div>'),
        'flex: 1', chip('ON', t['ok']))
    devices = panel('PAIRED DEVICES', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 0">'
        f'{dev_row("COCKPIT PANEL", "Connected · this screen", "CONTROLS", t["ok"], True)}'
        f'{dev_row("TABLET 1", "Connected · 12 ms", "CONTROLS", t["ok"])}'
        f'{dev_row("TABLET 2", "Offline since yesterday", "DISPLAY ONLY", t["line"])}'
        f'<span style="flex: 1"></span>{para("Each device is display only or display and controls. Revoke needs a hold of 2 s and ends its access at once.")}</div>'),
        'width: 560px; flex: none', chip('2 OF 3 CONNECTED', t['txt']))
    return setup_frame('CONNECTION', game + server + devices)


def page_rule(when, page, on=True):
    t = T
    return (f'<button type="button" style="font-family: inherit; height: 66px; box-sizing: border-box; padding: 0 12px; display: flex; align-items: center; gap: 10px; text-align: left; '
            f'background: {t["raised"] if on else "transparent"}; border: 1px solid {t["line"]}; color: {t["txt"]}; cursor: pointer; min-width: 0">'
            f'<span style="flex: 1; min-width: 0; font-size: 18px; font-weight: 600; letter-spacing: 0.04em; color: {t["txt"] if on else t["dim"]}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{when}</span>'
            f'<span style="font-size: 18px; font-weight: 700; letter-spacing: 0.06em; color: {t["acc"] if on else t["dim"]}; white-space: nowrap">→ {page}</span>'
            f'<span style="width: 52px; flex: none; text-align: right; font-size: 18px; font-weight: 700; color: {t["txt"] if on else t["dim"]}">{"ON" if on else "OFF"}</span></button>')


def layout_setup_display():
    t = T
    two = 'display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 16px'
    display = panel('DISPLAY AND SOUND', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px"><div style="{two}">'
        f'{fld("THEME", sel("AUTO · by ship manufacturer"))}{fld("SCREEN", sel("Display 2 · 1920 × 720"))}'
        f'{fld("UI SCALE", stepper("100 %"))}{fld("SOUND VOLUME", stepper("70 %"))}'
        f'{fld("LAMP NAMES", segs(["API · QDRV", "IN-GAME · QTM"], "API · QDRV", fs=18))}{fld("NIGHT MODE", segs(["OFF", "ON"], "OFF"))}'
        f'{fld("TOUCH WITHOUT TAKING FOCUS", segs(["OFF", "ON"], "ON"))}{fld("ALWAYS ON TOP", segs(["OFF", "ON"], "ON"))}</div>'
        f'{para("Touch without taking focus keeps the game window active while you tap this screen.")}</div>'),
        'width: 800px; flex: none')
    pages = panel('AUTO PAGE', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; gap: 16px">{fld("AUTO PAGE", segs(["OFF", "ON"], "ON"), "flex: 1")}{fld("AFTER A MANUAL PAGE CHANGE, WAIT", stepper("30 s"), "flex: 1")}</div>'
        f'<div style="{two.replace("12px 16px", "8px 12px")}">'
        f'{page_rule("ON FOOT", "ON FOOT")}{page_rule("PILOT SEAT", "FLIGHT")}{page_rule("ROUTE SET", "QUANTUM")}{page_rule("GEAR DOWN", "LANDING")}'
        f'{page_rule("MINING MODE", "MINING")}{page_rule("SALVAGE MODE", "SALVAGE")}{page_rule("SCAN MODE", "SCAN", False)}{page_rule("MAJOR ALERT", "STAY", True)}</div>'
        f'{para("The page only changes what is shown. It never sends an action.")}</div>'),
        'flex: 1', chip('ON', t['ok']))
    return setup_frame('DISPLAY', display + pages)


def layout_setup_about():
    t = T
    about = panel('ABOUT', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; align-items: center; gap: 16px">{mark()}<div style="display: flex; flex-direction: column; gap: 4px">'
        f'<span style="font-size: 30px; font-weight: 700; letter-spacing: 0.08em; color: {t["txt"]}">' + APP_NAME + '</span>'
        f'<span style="font-size: 20px; font-weight: 600; color: {t["dim"]}">Version 0.x.y · [BUILD DATE]</span></div></div>'
        f'{para("Unofficial fan tool for Star Citizen. Not endorsed by or affiliated with Cloud Imperium Games or Roberts Space Industries. [FINAL WORDING FROM THE DEVELOPER TERMS]")}'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 16px">{lines([("SDK PIN", "[SDK TAG]"), ("SUPPORT AND PRIVACY", "[CONTACT]")])}</div>'
        f'<div style="display: flex; gap: 10px">{btn("LICENCES", style="flex: 1")}{btn("RELEASES PAGE", style="flex: 1")}</div></div>'),
        'width: 520px; flex: none')
    item = lambda txt: (f'<li style="font-size: 20px; line-height: 1.35; color: {t["txt"]}">{txt}</li>')
    news = panel("WHAT'S NEW", (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'<div style="display: flex; flex-direction: column; gap: 10px">{lab("IN VERSION 0.x.y")}'
        f'<ul style="margin: 0; padding-left: 22px; display: flex; flex-direction: column; gap: 8px">{item("[First change of this version]")}{item("[Second change of this version]")}{item("[Third change of this version]")}</ul></div>'
        f'{para("Shown once after every update. The full history is in the changelog.")}'
        f'{btn("FULL CHANGELOG")}</div>'),
        'flex: 1', chip('0.x.y', t['txt']))
    data = panel('DATA AND DIAGNOSTICS', (
        f'<div style="flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px">'
        f'{para("All data stays on this PC and on paired devices. No cloud, no analytics.", 18, t["txt"])}'
        f'{fld("CAPTURE FOR BUG REPORTS", segs(["OFF", "RECORD"], "OFF"))}'
        f'{para("Capture files contain player data. Keep them private.")}'
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px">{btn("OPEN LOG FOLDER", fs=17, style="padding: 0 8px")}{btn("EXPORT SETTINGS", fs=17, style="padding: 0 8px")}'
        f'{btn("IMPORT SETTINGS", fs=17, style="padding: 0 8px")}{btn("RESET · HOLD 2 s", "danger", fs=17, style="padding: 0 8px")}</div></div>'),
        'width: 560px; flex: none')
    return setup_frame('ABOUT', about + news + data)


def page(title, body, t, css=''):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="{t['fonturl']}">
<style>
body{{margin:0}}
a{{color:{t['acc']}}}a:hover{{color:{t['txt']}}}
{css}</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1920,"height":720}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''


BOARDS = [
    ('Main.dc.html', 't1', layout_a, 'Layout A · Three-zone cockpit', 0, 0),
    ('LayoutB.dc.html', 't1', layout_b, 'Layout B · Triple MFD', 2000, 0),
    ('LayoutC.dc.html', 't1', layout_c, 'Layout C · Control deck', 4000, 0),
    ('StyleCold.dc.html', 't1', layout_a, 'Style 1 · Cold blue (first draft, replaced by lavender)', 0, 1200),
    ('StyleField.dc.html', 't2', layout_a, 'Style 2 · Field green (evokes Anvil)', 2000, 1200),
    ('StyleIndustrial.dc.html', 't3', layout_a, 'Style 3 · Industrial yellow (evokes Argo)', 4000, 1200),
    ('A-Quantum.dc.html', 't1b', layout_a_quantum, 'Layout A · Quantum page', 0, 2400),
    ('A-Mining.dc.html', 't1b', layout_a_mining, 'Layout A · Mining page', 2000, 2400),
    ('A-States.dc.html', 't1b', layout_states, 'Layout A · States', 4000, 2400),
    ('Icons.dc.html', 't1b', layout_icons, 'Icon set · draft', 0, 3320),
    ('A-Landing.dc.html', 't1b', layout_a_landing, 'Layout A · Landing page', 0, 4520),
    ('A-Scan.dc.html', 't1b', layout_a_scan, 'Layout A · Scan page', 2000, 4520),
    ('A-OnFoot.dc.html', 't1b', layout_a_foot, 'Layout A · On foot page', 4000, 4520),
    ('A-OnFoot-Emotes.dc.html', 't1b', layout_a_foot_emotes, 'Layout A · On foot page · emote picker', 8000, 4520),
    ('A-Salvage.dc.html', 't1b', layout_a_salvage, 'Layout A · Salvage page', 6000, 4520),
    # Tuned-Flight.dc.html (0, 5720) is NOT generated any more: Martin marked it up by hand on the canvas. Keep it as it is.
    ('A-Flight.dc.html', 't1b', layout_a, 'Layout A · Flight page · SCM · alert shown', 2000, 5720),
    ('A-Flight-Quiet.dc.html', 't1b', layout_a_quiet, 'Layout A · Flight page · NAV · no alert', 4000, 5720),
    ('Setup-Rules.dc.html', 't1b', layout_setup_rules, 'Setup · Alert rules and rule editor', 0, 7400),
    ('Setup-Connection.dc.html', 't1b', layout_setup_connection, 'Setup · Connection and paired devices', 2000, 7400),
    ('Setup-Display.dc.html', 't1b', layout_setup_display, 'Setup · Display and auto page', 4000, 7400),
    ('Setup-About.dc.html', 't1b', layout_setup_about, 'Setup · About', 6000, 7400),
]

os.makedirs(ROOT, exist_ok=True)
boards, order = {}, []
for fn, th, fnc, title, x, y in BOARDS:
    T.clear(); T.update(THEMES[th])
    html = page(title, fnc(), T, BOARD_CSS.get(fn, ''))
    with open(os.path.join(ROOT, fn), 'w', encoding='utf-8') as f:
        f.write(html)
    boards[fn] = {'x': x, 'y': y, 'w': 1920, 'h': 720, 'title': title}
    order.append(fn)
    print(fn, len(html))

index = {
    'v': 3, 'createdOnFiles': {'v': 1, 'at': '2026-12-19T11:10:00Z'}, 'title': 'Touch cockpit UI directions',
    'launch': {'view': 'canvas'}, 'pages': [], 'boards': boards, 'order': order,
    'notes': {
        'rowLayouts': {'x': 0, 'y': -300, 'text': 'Layout directions · 1920×720 · same style', 'kind': 'title1', 'maxW': 5920},
        'rowStyles': {'x': 0, 'y': 900, 'text': 'Style directions · same layout (A) · own artwork, manufacturer mood only', 'kind': 'title1', 'maxW': 5920},
        'rowPagesA': {'x': 0, 'y': 2100, 'text': 'Layout A · RSI style (lavender and amber, chosen) · Quantum, Mining, States', 'kind': 'title1', 'maxW': 5920},
        'rowPagesA2': {'x': 0, 'y': 4220, 'text': 'Layout A · RSI style (lavender, amber, chosen) · Landing, Scan, On foot', 'kind': 'title1', 'maxW': 5920},
        'physical': {'x': -480, 'y': 0, 'w': 380, 'fill': 'blue',
                     'text': 'Real size: a 12.3-inch 1920×720 panel is about 293 × 110 mm (167 ppi). A 10 mm finger target is 66 px. Every control here is at least 64 px high; labels are 16 px or larger. All values are sample data. Only data and actions that the 5.0 API offers are shown.'},
    },
    'designSystems': [],
}
with open(os.path.join(ROOT, 'canvas.json'), 'w', encoding='utf-8') as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
