(function () {
  'use strict';

  function validDate(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const date = new Date(value + 'T12:00:00Z');
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
  }

  function berlinDay(now) {
    const parts = new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Berlin', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(now);
    const part = type => parts.find(p => p.type === type).value;
    return `${part('year')}-${part('month')}-${part('day')}`;
  }

  function eligible(config, now = new Date()) {
    if (!config || config.enabled !== true || typeof config.campaign !== 'string' || !config.campaign.trim()) return false;
    if (!['showFrom', 'closedFrom', 'closedThrough', 'reopensOn'].every(k => validDate(config[k]))) return false;
    if (config.closedFrom > config.closedThrough || config.reopensOn <= config.closedThrough || config.showFrom > config.closedThrough) return false;
    const today = berlinDay(now);
    return config.showFrom <= today && today < config.reopensOn;
  }

  const copy = {
    de: {
      eyebrow: 'Weihnachten im ROBERT.', title: 'Frohe Weihnachten.',
      intro: 'Wir wünschen euch schöne Feiertage und einen guten Start ins neue Jahr.',
      closed: 'Betriebsferien', reopening: 'Wieder für euch da', through: 'bis einschl.',
      pendingClosed: '[Zeitraum folgt]', pendingReopening: '[Datum folgt]',
      greeting: 'Wir freuen uns aufs Wiedersehen!', signature: 'Euer Team vom ROBERT.',
      close: 'Hinweis schließen', continue: 'Zur Website',
      alt: 'Franky im Weihnachtsmann-Kostüm auf der Terrasse des ROBERT.',
      preview: 'Vorschau · nicht veröffentlicht'
    },
    en: {
      eyebrow: 'Christmas at ROBERT.', title: 'Merry Christmas.',
      intro: 'Wishing you a wonderful Christmas and a happy new year.',
      closed: 'Holiday closure', reopening: 'Back open', through: 'through',
      pendingClosed: '[Dates to follow]', pendingReopening: '[Date to follow]',
      greeting: 'We look forward to seeing you again!', signature: 'Your team at ROBERT.',
      close: 'Close notice', continue: 'Continue to website',
      alt: 'Franky in a Santa costume on the terrace at ROBERT.',
      preview: 'Preview · not published'
    },
    fr: {
      eyebrow: 'Noël au ROBERT.', title: 'Joyeux Noël.',
      intro: 'Nous vous souhaitons de belles fêtes et une très belle année.',
      closed: 'Fermeture pour les fêtes', reopening: 'De retour', through: 'au',
      pendingClosed: '[Période à venir]', pendingReopening: '[Date à venir]',
      greeting: 'Au plaisir de vous retrouver !', signature: 'L’équipe du ROBERT.',
      close: 'Fermer l’annonce', continue: 'Découvrir le site',
      alt: 'Franky en costume de père Noël sur la terrasse du ROBERT.',
      preview: 'Aperçu · non publié'
    }
  };

  // The same scheduling code is exercised in the local Node checks.
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { validDate, berlinDay, eligible };
    return;
  }

  function start() {
    const source = document.getElementById('robert-holiday-config');
    if (!source || document.getElementById('robert-holiday')) return;
    let config;
    try { config = JSON.parse(source.textContent); } catch (_) { return; }
    if (!config || typeof config !== 'object' || Array.isArray(config)) return;
    const preview = config.preview === true && ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
    if (!preview && !eligible(config)) return;
    if (typeof HTMLDialogElement === 'undefined') return;
    // Don't compete with an already open navigation or gallery dialog.
    if (document.querySelector('dialog[open], [role="dialog"][aria-modal="true"]')) return;
    const key = 'robert-holiday:' + (preview ? 'preview:' : '') + config.campaign + ':' + config.closedFrom + ':' + config.reopensOn;
    try { if (sessionStorage.getItem(key)) return; } catch (_) { return; }
    const lang = document.documentElement.lang.slice(0, 2);
    const words = copy[lang] || copy.de;
    const dateFormat = new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : (lang in copy ? lang : 'de'), {
      day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'Europe/Berlin'
    });
    const format = value => dateFormat.format(new Date(value + 'T12:00:00Z'));
    const element = (tag, className, text) => {
      const node = document.createElement(tag);
      node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    };
    const dialog = element('dialog', 'rr-holiday');
    dialog.id = 'robert-holiday';
    dialog.setAttribute('aria-labelledby', 'rr-holiday-title');
    dialog.setAttribute('aria-describedby', 'rr-holiday-dates');
    const close = element('button', 'rr-holiday__close', '×');
    close.type = 'button';
    close.setAttribute('aria-label', words.close);
    const layout = element('div', 'rr-holiday__layout');
    const photo = element('img', 'rr-holiday__photo');
    try {
      const imageURL = new URL(config.image, location.href);
      if (imageURL.origin !== location.origin || !['http:', 'https:'].includes(imageURL.protocol)) return;
      photo.src = imageURL.href;
    } catch (_) { return; }
    photo.alt = words.alt;
    photo.width = 1024;
    photo.height = 1536;
    const body = element('div', 'rr-holiday__body');
    const title = element('h2', 'rr-holiday__title', words.title);
    title.id = 'rr-holiday-title';
    const dates = element('dl', 'rr-holiday__dates');
    dates.id = 'rr-holiday-dates';
    const completeDates = ['closedFrom', 'closedThrough', 'reopensOn'].every(k => validDate(config[k]));
    dates.append(
      element('dt', '', words.closed),
      element('dd', '', completeDates ? format(config.closedFrom) + ' ' + words.through + ' ' + format(config.closedThrough) + (lang === 'fr' ? ' inclus' : '') : words.pendingClosed),
      element('dt', '', words.reopening),
      element('dd', '', completeDates ? format(config.reopensOn) : words.pendingReopening)
    );
    const proceed = element('button', 'rr-holiday__continue', words.continue);
    proceed.type = 'button';
    const ornament = element('span', 'rr-holiday__ornament', '✦');
    ornament.setAttribute('aria-hidden', 'true');
    body.append(ornament, title, dates, element('p', 'rr-holiday__signature', words.signature), proceed);
    if (preview) body.append(element('p', 'rr-holiday__preview', words.preview));
    const brand = element('p', 'rr-holiday__brand', 'ROBERT.');
    layout.append(photo, brand, body);
    dialog.append(close, layout);
    document.body.append(dialog);
    const previousFocus = document.activeElement;
    const closeDialog = () => dialog.close();
    close.addEventListener('click', closeDialog);
    proceed.addEventListener('click', closeDialog);
    dialog.addEventListener('keydown', event => {
      if (event.key !== 'Tab') return;
      if (event.shiftKey && document.activeElement === close) {
        event.preventDefault();
        proceed.focus();
      } else if (!event.shiftKey && document.activeElement === proceed) {
        event.preventDefault();
        close.focus();
      }
    });
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) closeDialog();
    });
    dialog.addEventListener('close', () => {
      document.documentElement.classList.remove('rr-holiday-open');
      if (previousFocus instanceof HTMLElement && previousFocus !== document.body && previousFocus.isConnected) previousFocus.focus({ preventScroll: true });
      dialog.remove();
    }, { once: true });
    try {
      dialog.showModal();
      document.documentElement.classList.add('rr-holiday-open');
      sessionStorage.setItem(key, 'seen');
      close.focus({ preventScroll: true });
    } catch (_) {
      document.documentElement.classList.remove('rr-holiday-open');
      dialog.remove();
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
}());
