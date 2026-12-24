// Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
// SPDX-License-Identifier: GPL-3.0-or-later
// Omninstall: the drivers of a Mac, macOS 11 and later. https://github.com/qhero256/omninstall
//
//   osascript -l JavaScript Omninstall-Drivers-Mac.js            a page with every device, and what to do
//   … --list [--all]   the same, in the terminal                 … --json   the same, for other programs
//   … --update [--yes] install what Apple offers for your devices; macOS itself is updated from System Settings
//
// It reads with the tools of macOS (ioreg, system_profiler, softwareupdate). It installs nothing of its own,
// downloads nothing from anywhere else and sends nothing to anybody.
ObjC.import('Foundation');
const app = Application.currentApplication();
app.includeStandardAdditions = true;

const TEXT = {
  es: {
    title: 'Drivers de tu Mac', reading: 'Leyendo tus dispositivos y preguntando a Apple qué hay nuevo (medio minuto)…',
    device: 'Dispositivo', driver: 'Driver', version: 'Versión', from: 'De quién es', state: 'Estado', internal: 'Piezas internas', others: 'Drivers que has añadido tú (de otras marcas)', devices: 'Dispositivos',
    ok: 'Al día', update: 'Hay versión nueva: {0}', system: 'Se actualiza con {0}', none: 'No necesita driver', missing: 'Sin driver', approve: 'Espera tu permiso', restart: 'Listo al reiniciar', program: 'Lo maneja su aplicación', maker: 'Lo actualiza su fabricante', unknown: 'No se sabe si está al día', off: 'Apagado',
    s_all: '{0} dispositivos: todos tienen driver.', s_bad: '{0} dispositivos: {1} con problemas.', s_new: 'Apple tiene algo nuevo: {0}.', s_none: 'Apple no tiene nada más nuevo.', s_unknown: 'No se ha podido preguntar a Apple si hay algo nuevo.', s_third: 'Drivers de otras marcas: {0}.',
    n_apple: 'En un Mac, los drivers de Apple vienen dentro de macOS y se ponen al día con él.', n_macos: 'macOS y sus drivers se actualizan juntos, en Ajustes → General → Actualización de software.', n_newer: 'También hay un macOS nuevo ({0}): es un cambio de sistema, no hace falta para tener los drivers al día.',
    n_missing: 'macOS no tiene driver para él. Mira si su fabricante tiene uno para tu versión de macOS.', n_program: 'macOS no pone un driver para él: lo usa directamente la aplicación de su fabricante. Es normal.',
    n_approve: 'Está instalado, pero macOS no lo deja funcionar hasta que lo permitas en Ajustes → General → Ítems de inicio y extensiones (o Privacidad y seguridad).', n_restart: 'Reinicia el Mac para terminar.', n_maker: 'Apple no actualiza este: lo hace la aplicación de su fabricante ({0}).', n_off: 'Está en el Mac, pero macOS no lo usa ahora.', n_unsigned: 'No lleva firma: no se puede saber quién lo hizo.', n_auto: 'Este Mac tiene apagada la búsqueda automática de actualizaciones: enciéndela en Ajustes → General → Actualización de software.',
    b_settings: 'Abrir Ajustes', b_update: 'Actualizar', b_close: 'Cerrar', q_update: 'Se va a instalar, desde Apple: {0}. macOS te pedirá la contraseña de administrador. ¿Seguimos?', u_none: 'No hay drivers sueltos que actualizar.', u_done: 'Instalado: {0}', u_fail: 'No se ha instalado: {0}', u_no: 'No se ha cambiado nada.', page: 'Página con la lista: {0}',
    k: { gpu: 'Gráfica', wifi: 'Wi-Fi', net: 'Red', audio: 'Sonido', bluetooth: 'Bluetooth', camera: 'Cámara', disk: 'Disco', usb: 'USB', printer: 'Impresora', system: 'Sistema', board: 'Pieza interna', other: 'Otro' },
  },
  en: {
    title: 'Drivers of your Mac', reading: 'Reading your devices and asking Apple what is new (half a minute)…',
    device: 'Device', driver: 'Driver', version: 'Version', from: 'Whose it is', state: 'State', internal: 'Internal pieces', others: 'Drivers you have added (from other brands)', devices: 'Devices',
    ok: 'Up to date', update: 'New version: {0}', system: 'Updated with {0}', none: 'It needs no driver', missing: 'No driver', approve: 'Waiting for your permission', restart: 'Ready after a restart', program: 'Its application handles it', maker: 'Its maker updates it', unknown: 'Not known if up to date', off: 'Off',
    s_all: '{0} devices: all of them have a driver.', s_bad: '{0} devices: {1} with problems.', s_new: 'Apple has something new: {0}.', s_none: 'Apple has nothing newer.', s_unknown: 'It was not possible to ask Apple whether there is something new.', s_third: 'Drivers from other brands: {0}.',
    n_apple: 'On a Mac, Apple drivers come inside macOS and are updated with it.', n_macos: 'macOS and its drivers are updated together, in Settings → General → Software Update.', n_newer: 'There is also a new macOS ({0}): that is a change of system, not needed to have the drivers up to date.',
    n_missing: 'macOS has no driver for it. Check whether its maker has one for your version of macOS.', n_program: 'macOS gives it no driver: the application of its maker uses it directly. That is normal.',
    n_approve: 'It is installed, but macOS does not let it work until you allow it in Settings → General → Login Items & Extensions (or Privacy & Security).', n_restart: 'Restart the Mac to finish.', n_maker: 'Apple does not update this one: the application of its maker does ({0}).', n_off: 'It is on the Mac, but macOS is not using it now.', n_unsigned: 'It is not signed: nobody can tell who made it.', n_auto: 'This Mac does not look for updates by itself: turn that on in Settings → General → Software Update.',
    b_settings: 'Open Settings', b_update: 'Update', b_close: 'Close', q_update: 'This is going to be installed, from Apple: {0}. macOS will ask for the administrator password. Shall we go on?', u_none: 'There are no separate drivers to update.', u_done: 'Installed: {0}', u_fail: 'Not installed: {0}', u_no: 'Nothing has been changed.', page: 'Page with the list: {0}',
    k: { gpu: 'Graphics', wifi: 'Wi-Fi', net: 'Network', audio: 'Sound', bluetooth: 'Bluetooth', camera: 'Camera', disk: 'Disk', usb: 'USB', printer: 'Printer', system: 'System', board: 'Internal piece', other: 'Other' },
  },
};
const LANG = (ObjC.deepUnwrap($.NSLocale.preferredLanguages) || ['en']).map(l => l.split('-')[0]).find(l => TEXT[l]) || 'en';
const t = (key, ...a) => (TEXT[LANG][key] || TEXT.en[key]).replace(/\{(\d)\}/g, (_, i) => a[i]);
const kindName = k => TEXT[LANG].k[k] || k;

const quote = s => "'" + String(s).replace(/'/g, "'\\''") + "'";
// A device writes its own name: it must not move the cursor of a terminal nor break a line.
const plain = s => String(s === undefined || s === null ? '' : s).replace(/[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+/g, ' ').trim();
const esc = s => plain(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
function sh(cmd, options) {
  try { return app.doShellScript(cmd, Object.assign({ alteringLineEndings: false }, options)); } catch (e) { return ''; }
}
function object(text) {   // a property list, as plain JavaScript; its binary pieces, as hexadecimal
  text = text.replace(/<data[^>]*>([^<]*)<\/data>/g, (_, b) => `<string>${hex(b)}</string>`);
  const p = $.NSPropertyListSerialization.propertyListWithDataOptionsFormatError($(text).dataUsingEncoding($.NSUTF8StringEncoding), 0, null, null);
  if (p.isNil() || !$.NSJSONSerialization.isValidJSONObject(p)) return null;
  return JSON.parse($.NSString.alloc.initWithDataEncoding($.NSJSONSerialization.dataWithJSONObjectOptionsError(p, 0, null), $.NSUTF8StringEncoding).js);
}
function hex(base64) {
  const abc = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  let bits = 0, n = 0, out = '';
  for (const c of base64) {
    const v = abc.indexOf(c);
    if (v < 0) continue;
    bits = (bits << 6 | v) & 0xffff; n += 6;
    if (n >= 8) { n -= 8; out += (bits >> n & 255).toString(16).padStart(2, '0'); }
  }
  return out;
}
const number = h => typeof h === 'string' ? parseInt((h.match(/../g) || ['0']).reverse().join(''), 16) : h || 0;   // little-endian
const registry = cls => object(sh(`/usr/sbin/ioreg -a -r -l -w0 -c ${cls}`)) || [];
function profile(...types) {
  try { return JSON.parse(sh(`/usr/sbin/system_profiler -json -detailLevel full ${types.join(' ')} 2>/dev/null`)); } catch (e) { return {}; }
}
const info = path => object(sh(`/usr/bin/plutil -convert xml1 -o - ${quote(path + '/Contents/Info.plist')} 2>/dev/null`)) || {};

const VENDORS = { '8086': 'Intel', '10de': 'NVIDIA', '1002': 'AMD', '14e4': 'Broadcom', '106b': 'Apple', '05ac': 'Apple', '1af4': 'Virtio', '144d': 'Samsung', '1b21': 'ASMedia', '1912': 'Renesas', '10ec': 'Realtek', '0bda': 'Realtek', '168c': 'Qualcomm Atheros', '1b73': 'Fresco Logic', '1d6a': 'Marvell', '15b7': 'SanDisk', '046d': 'Logitech' };
const apple = id => /^(com\.apple\.|$)/.test(id);

// What drives a node: the drivers macOS has attached to it, and whether a program has it open.
function drives(node) {
  const kids = node.IORegistryEntryChildren || [];
  return {
    drivers: kids.filter(c => c.CFBundleIdentifier && c.IOProviderClass && !/UserClient|LegacyClient|CompositeDevice/.test(c.IOObjectClass + c.IOClass)).map(c => c.CFBundleIdentifier),
    programs: kids.map(c => /, (.+)$/.exec(c.IOUserClientCreator || '')).filter(Boolean).map(m => m[1]),
  };
}
function every(nodes, test, seen = new Map()) {   // the same node comes out several times: once is enough
  for (const n of nodes || []) {
    if (test(n) && !seen.has(n.IORegistryEntryID)) seen.set(n.IORegistryEntryID, n);
    every(n.IORegistryEntryChildren, test, seen);
  }
  return [...seen.values()];
}

function pciDevices() {
  const NEED = { 1: 'disk', 2: 'net', 3: 'gpu', 4: 'audio' };   // without a driver these do nothing; the rest of the board needs none
  return every(registry('IOPCIDevice'), n => n['class-code'] !== undefined).map(n => {
    const code = number(n['class-code']), vendor = number(n['vendor-id']).toString(16).padStart(4, '0'), id = number(n['device-id']).toString(16).padStart(4, '0');
    const { drivers, programs } = drives(n), kind = code >> 8 === 0x0280 ? 'wifi' : code >> 8 === 0x0c03 ? 'usb' : NEED[code >> 16] || 'board';
    const model = typeof n.model === 'string' && /^([2-7][0-9a-f])+(00)*$/.test(n.model) ? n.model.replace(/../g, h => h === '00' ? '' : String.fromCharCode(parseInt(h, 16))) : '';
    const idle = !drivers.length && !programs.length, bad = idle && (kind !== 'board' || [0, 0xff].includes(code >> 16) && vendor !== '106b');   // 0 and 0xff: it does not say what it is
    return row({ name: model || `${VENDORS[vendor] || 'PCI'} ${kindName(kind)} (${vendor}:${id})`, kind, ids: [`pci:${vendor}:${id}`], drivers, state: bad ? 'missing' : idle ? 'none' : 'ok', internal: !bad && drivers.every(apple) });
  });
}

function usbDevices() {
  return every(registry('IOUSBHostDevice'), n => n.idVendor !== undefined && n.idProduct !== undefined && n.bInterfaceNumber === undefined).map(n => {
    const faces = every(n.IORegistryEntryChildren, c => c.bInterfaceNumber !== undefined && c.idVendor === n.idVendor && c.idProduct === n.idProduct);
    const all = [n, ...faces].map(drives), drivers = [...new Set([].concat(...all.map(a => a.drivers)))], programs = [].concat(...all.map(a => a.programs));
    const vendor = n.idVendor.toString(16).padStart(4, '0'), id = n.idProduct.toString(16).padStart(4, '0');
    const classes = faces.map(f => f.bInterfaceClass), kind = { 1: 'audio', 14: 'camera', 7: 'printer', 8: 'disk', 224: 'bluetooth', 2: 'net' }[classes.find(c => [1, 14, 7, 8, 224, 2].includes(c))] || 'usb';
    const state = drivers.length ? 'ok' : programs.length || !classes.length || classes.every(c => c >= 254) ? 'program' : 'missing';
    const name = [n['USB Vendor Name'] || n.kUSBVendorString, n['USB Product Name'] || n.kUSBProductString || n.IORegistryEntryName].map(plain).filter((s, i, a) => s && s !== 'IOUSBHostDevice' && !(i === 0 && plain(a[1]).startsWith(s))).join(' ') || `USB (${vendor}:${id})`;
    return row({ name, kind, ids: [`usb:${vendor}:${id}`], drivers, state, internal: n.bDeviceClass === 9 && state === 'ok' });   // a hub
  });
}

// The pieces of the Mac by the name people know. Their drivers are Apple's, and come with macOS.
function pieces() {
  const p = profile('SPDisplaysDataType', 'SPAirPortDataType', 'SPBluetoothDataType', 'SPAudioDataType', 'SPCameraDataType', 'SPNVMeDataType', 'SPSerialATADataType', 'SPPrintersDataType', 'SPEthernetDataType'), out = [];
  const add = (kind, name, more = {}) => { if (plain(name)) out.push(row(Object.assign({ name: plain(name), kind, drivers: [''], state: 'ok' }, more))); };
  const firm = v => v ? { firmware: plain(v) } : {};
  for (const g of p.SPDisplaysDataType || []) add('gpu', g.sppci_model || g._name);
  for (const a of p.SPAirPortDataType || []) for (const i of a.spairport_airport_interfaces || []) if (i.spairport_wireless_card_type || i._name === 'en0') add('wifi', /airport_wireless_card_type_airport_extreme/.test(i.spairport_wireless_card_type) ? `AirPort Extreme ${plain((/\(([^)]+)\)/.exec(i.spairport_wireless_card_type) || [])[1])}` : i.spairport_wireless_card_type || 'Wi-Fi', firm(i.spairport_wireless_firmware_version));
  for (const b of p.SPBluetoothDataType || []) { const c = b.controller_properties || {}; if (c.controller_chipset || c.controller_firmwareVersion) add('bluetooth', `Bluetooth ${plain(c.controller_chipset)}`, firm(c.controller_firmwareVersion)); }
  for (const a of p.SPAudioDataType || []) for (const d of a._items || []) if (!/virtual|aggregate/.test(d.coreaudio_device_transport)) add('audio', d._name, { maker: plain(d.coreaudio_device_manufacturer), bus: plain(d.coreaudio_device_transport) });
  for (const c of p.SPCameraDataType || []) add('camera', c._name);
  for (const type of ['SPNVMeDataType', 'SPSerialATADataType']) for (const c of p[type] || []) for (const d of c._items || []) add('disk', d.device_model || d._name, firm(d.device_revision));
  for (const e of p.SPEthernetDataType || []) add('net', e._name);
  for (const i of p.SPPrintersDataType || []) if (i.ppd || i.uri) add('printer', i._name, { drivers: [plain(i.ppd)], version: plain(i.ppdfileversion), from: /airprint|generic/i.test(i.ppd) ? 'Apple' : plain(i.ppd).split(' ')[0] });
  return out;
}

const signer = path => plain((/^Authority=(?:Developer ID Application: )?(.+?)(?: \([A-Z0-9]{10}\))?$/m.exec(sh(`/usr/bin/codesign -dv --verbose=2 ${quote(path)} 2>&1`)) || [])[1]);
const SHIPPED = /^(HighPoint(IOP|RR)|SoftRAID|ArcMSR|ATTO\w+|CalDigitHDProDrv|hp_io_enabler_compound)$/;   // other brands' kexts that macOS itself brings
const isApple = who => /^(Software Signing|Apple |macOS )/.test(who);

// What other brands have added to macOS: system extensions, kernel extensions and sound drivers.
function added(loaded) {
  const out = [], teams = {};
  for (const line of sh('/usr/bin/systemextensionsctl list 2>/dev/null').split('\n')) {
    const m = /^([* \t]*)([A-Z0-9]{10})\s+([\w.-]+) \(([^)]*)\)\s+(.*?)\s+\[(.*)\]\s*$/.exec(line);
    if (!m) continue;
    const [, , team, id, version, name, status] = m;
    if (/terminated|uninstall/.test(status)) continue;   // it is going away
    teams[team] = teams[team] || plain(id.split('.')[1]);
    out.push(row({ name: name || id, kind: 'system', ids: [id], drivers: [id], version: version.split('/')[0], from: teams[team], state: /waiting for user/.test(status) ? 'approve' : /reboot/.test(status) ? 'restart' : /enabled/.test(status) ? 'maker' : 'off', third: true }));
  }
  for (const path of sh('/bin/ls -d /Library/Extensions/*.kext /Library/Audio/Plug-Ins/HAL/*.driver 2>/dev/null; true').split('\n').filter(Boolean)) {
    const i = info(path), id = plain(i.CFBundleIdentifier), who = signer(path), kext = /\.kext$/.test(path);
    if (apple(id) || isApple(who)) continue;
    const running = kext ? loaded[id] : true, name = plain(path.split('/').pop().replace(/\.\w+$/, ''));
    out.push(row({ name, kind: kext ? 'system' : 'audio', ids: [id], drivers: [id], version: plain(running && running !== true ? running : i.CFBundleShortVersionString || i.CFBundleVersion), from: who || plain(id.split('.')[1]), state: running ? 'maker' : 'off', unsigned: !who, third: running || !SHIPPED.test(name), internal: !running && SHIPPED.test(name) }));
  }
  return out;
}

const row = r => Object.assign({ ids: [], drivers: [], version: '', from: '', notes: [], updates: [], internal: false, third: false }, r);

// What Apple offers. «There is nothing» is only believed when Apple says so.
function offers() {
  const text = sh('/usr/sbin/softwareupdate --list 2>&1');
  const list = [];
  for (const m of text.matchAll(/^\s*\* (?:Label: )?(.+)\n\s*(.+)$/gm)) {
    const field = name => plain((new RegExp(`${name}: (.*?)(?:, (?=[A-Z][a-z]+: )|,?\\s*$)`).exec(m[2]) || [])[1]);
    list.push({ label: m[1].trim(), title: field('Title') || plain(m[1]), version: field('Version'), restart: /restart/i.test(m[2]) });
  }
  return { known: list.length > 0 || /No new software available/i.test(text), list: list.filter(u => !/^(Safari|Command Line Tools)/i.test(u.title)) };
}

function report() {
  const loaded = {};
  for (const m of sh('/usr/bin/kmutil showloaded --list-only 2>/dev/null').matchAll(/\s([\w.-]+\.[\w.-]+) \(([\w.]+)\)/g)) loaded[m[1]] = m[2];
  const news = offers(), macos = plain(sh('/usr/bin/sw_vers -productVersion')), hw = ((profile('SPHardwareDataType').SPHardwareDataType) || [{}])[0];
  const bigger = news.list.filter(u => /^macOS/i.test(u.title) && u.version && u.version.split('.')[0] !== macos.split('.')[0]);
  news.list = news.list.filter(u => !bigger.includes(u));
  const system = news.list.filter(u => u.restart), loose = news.list.filter(u => !u.restart), notes = [t('n_apple')];
  const usb = usbDevices(), named = pieces();
  // a USB headset or camera comes by both roads: the one that knows its driver stays
  const twice = named.filter(p => ['audio', 'camera'].includes(p.kind) && usb.some(u => u.name.includes(p.name)));
  const devices = [...named.filter(p => !twice.includes(p)), ...usb, ...pciDevices()], third = added(loaded);
  if (/^0\s*$/.test(sh('/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate AutomaticCheckEnabled 2>/dev/null; true'))) notes.push(t('n_auto'));
  for (const d of [...devices, ...third]) {
    const own = d.drivers.filter(x => x && !apple(x));
    d.from = d.from || (own.length ? own.map(x => x.split('.')[1]).join(', ') : d.drivers.length ? 'Apple' : '');
    d.version = d.version || own.map(x => loaded[x]).filter(Boolean).join(', ') || (d.from === 'Apple' ? `macOS ${macos}` : '');
    if (d.state === 'ok' && own.length) d.state = 'maker';
    if (d.state === 'ok') d.state = !news.known ? 'unknown' : system.length ? 'system' : 'ok';
    if (d.state === 'system') d.updates = system.map(u => u.label);
    const say = { missing: 'n_missing', program: 'n_program', approve: 'n_approve', restart: 'n_restart', maker: 'n_maker', off: 'n_off' }[d.state];
    if (say) d.notes.push(t(say, d.from));
    if (d.unsigned) d.notes.push(t('n_unsigned'));
  }
  const all = [...third, ...devices, ...loose.map(u => row({ name: u.title, kind: 'other', ids: [`update:${u.label}`], drivers: [''], from: 'Apple', state: 'update', updates: [u.label], fresh: u.version }))];
  const order = ['missing', 'approve', 'restart', 'update', 'system', 'maker', 'unknown', 'program', 'ok', 'off', 'none'], kinds = Object.keys(TEXT.en.k);
  all.sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state) || kinds.indexOf(a.kind) - kinds.indexOf(b.kind) || a.name.localeCompare(b.name));
  if (system.length) notes.push(t('n_macos'));
  if (bigger.length) notes.push(t('n_newer', bigger.map(u => u.title).join(', ')));
  const seen = devices.filter(d => !d.internal), extra = third.filter(d => d.third).length, bad = all.filter(d => ['missing', 'approve'].includes(d.state)).length;
  const text = [bad ? t('s_bad', seen.length, bad) : t('s_all', seen.length), extra && t('s_third', extra), !news.known ? t('s_unknown') : news.list.length ? t('s_new', news.list.map(u => u.title).join(', ')) : t('s_none')].filter(Boolean).join(' ');
  return { system: { macos, build: plain(sh('/usr/bin/sw_vers -buildVersion')), chip: plain(hw.chip_type || sh('/usr/sbin/sysctl -n machdep.cpu.brand_string')), model: plain(hw.machine_name), id: plain(hw.machine_model) }, known: news.known, updates: news.list, notes, summary: { devices: seen.length, problems: bad, updates: news.list.length, text }, devices: all };
}

const stateText = (d, r) => ['update', 'system'].includes(d.state) ? t(d.state, d.fresh || r.updates.filter(u => d.updates.includes(u.label)).map(u => u.title).join(', ')) : t(d.state);

function list(r, all) {
  const out = [`${r.system.model} (${r.system.id}) · ${r.system.chip} · macOS ${r.system.macos} (${r.system.build})`, r.summary.text, ...r.notes.map(n => '! ' + n)];
  for (const d of r.devices) {
    if (d.internal && !all) continue;
    out.push('', `${kindName(d.kind)}: ${plain(d.name)}`, '  ' + [d.drivers.filter(Boolean).join(', '), d.version, d.firmware && `firmware ${d.firmware}`, d.from, stateText(d, r)].map(plain).filter(Boolean).join(' · '), ...d.notes.map(n => '  ' + plain(n)));
  }
  return out.join('\n');
}

function page(r) {
  const color = { missing: 'bad', approve: 'bad', restart: 'warn', update: 'new', system: 'new', none: 'mute', maker: 'mute', off: 'mute', unknown: 'mute', program: 'mute', ok: 'good' };
  const table = rows => `<table><tr>${['device', 'driver', 'version', 'from', 'state'].map(h => `<th>${esc(t(h))}</th>`).join('')}</tr>${rows.map(d => `<tr><td><b>${esc(d.name)}</b><small>${esc(kindName(d.kind))}</small></td><td>${d.drivers.filter(Boolean).map(esc).join('<br>')}</td><td>${esc(d.version)}${d.firmware ? `<small>firmware ${esc(d.firmware)}</small>` : ''}</td><td>${esc(d.from)}</td><td><i class="${color[d.state]}">${esc(stateText(d, r))}</i>${d.notes.map(n => `<small>${esc(n)}</small>`).join('')}</td></tr>`).join('')}</table>`;
  const part = (title, rows) => rows.length ? `<h2>${esc(title)}</h2>${table(rows)}` : '';
  const shown = r.devices.filter(d => !d.third && !d.internal), hidden = r.devices.filter(d => d.internal);
  return `<!DOCTYPE html><html lang="${LANG}"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><meta name="viewport" content="width=device-width"><title>${esc(t('title'))}</title>
<style>:root{color-scheme:light dark}body{font:15px/1.5 -apple-system,sans-serif;max-width:1080px;margin:40px auto;padding:0 20px}h1{margin:0}h2{margin:32px 0 8px;font-size:18px}p{margin:6px 0}table{width:100%;border-collapse:collapse;table-layout:fixed}th:nth-child(3),th:nth-child(4){width:15%}th,td{text-align:start;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid #8884;overflow-wrap:anywhere}th{font-size:12px;opacity:.7}small{display:block;opacity:.7}i{font-style:normal;font-weight:600}.bad{color:#d43c3c}.warn{color:#c77700}.new{color:#2f7cf6}.good{color:#249b57}.mute{opacity:.75}summary{margin-top:32px;cursor:pointer;font-weight:600}</style>
<h1>${esc(t('title'))}</h1><p>${esc(`${r.system.model} · ${r.system.chip} · macOS ${r.system.macos}`)}</p><p><b>${esc(r.summary.text)}</b></p>${r.notes.map(n => `<p>${esc(n)}</p>`).join('')}
${part(t('others'), r.devices.filter(d => d.third))}${part(t('devices'), shown)}${hidden.length ? `<details><summary>${esc(t('internal'))} (${hidden.length})</summary>${table(hidden)}</details>` : ''}<p><small>Omninstall · Qhero · qhero.net</small></p></html>`;
}

const settings = () => sh("/usr/bin/open 'x-apple.systempreferences:com.apple.Software-Update-Settings.extension' || /usr/bin/open 'x-apple.systempreferences:com.apple.preferences.softwareupdate'");

// Installs those labels, through Apple's own updater. Returns what it said.
function install(labels) {
  const root = sh('/usr/bin/id -u').trim() === '0';
  const text = sh(`/usr/sbin/softwareupdate --install ${labels.map(quote).join(' ')} 2>&1; true`, root ? {} : { administratorPrivileges: true });
  const left = text ? offers.raw() : labels;
  return labels.map(l => ({ label: l, ok: !left.includes(l) }));
}
offers.raw = () => [...sh('/usr/sbin/softwareupdate --list 2>&1').matchAll(/^\s*\* (?:Label: )?(.+)$/gm)].map(m => m[1].trim());

function update(r, yes) {
  const loose = r.updates.filter(u => !u.restart), system = r.updates.filter(u => u.restart), out = [];
  if (loose.length) {
    if (!yes) { try { app.displayDialog(t('q_update', loose.map(u => u.title).join(', ')), { buttons: [t('b_close'), t('b_update')], defaultButton: t('b_update'), cancelButton: t('b_close'), withTitle: 'Omninstall' }); } catch (e) { return t('u_no'); } }
    for (const x of install(loose.map(u => u.label))) out.push(t(x.ok ? 'u_done' : 'u_fail', x.label));
  } else out.push(t('u_none'));
  if (system.length) { out.push(t('s_new', system.map(u => u.title).join(', ')), t('n_macos')); if (!yes) settings(); }
  return out.join('\n');
}

function run(argv) {
  const has = a => (argv || []).includes(a);
  if (!has('--json')) console.log(t('reading'));
  const r = report();
  if (has('--json')) return JSON.stringify(r, null, 1);
  if (has('--list')) return list(r, has('--all'));
  if (has('--update')) return update(r, has('--yes'));
  const path = ObjC.unwrap($.NSTemporaryDirectory()) + 'omninstall-drivers.html';
  $(page(r)).writeToFileAtomicallyEncodingError(path, true, $.NSUTF8StringEncoding, null);
  sh(`/usr/bin/open ${quote(path)}`);
  if (r.updates.length) {
    app.activate();
    const loose = r.updates.some(u => !u.restart), go = loose ? t('b_update') : t('b_settings');
    try { app.displayDialog(r.summary.text + (loose ? '' : '\n\n' + t('n_macos')), { buttons: [t('b_close'), go], defaultButton: go, cancelButton: t('b_close'), withTitle: 'Omninstall' }); } catch (e) { return t('page', path); }
    return loose ? update(r, false) : (settings(), t('page', path));
  }
  return `${r.summary.text}\n${t('page', path)}`;
}
