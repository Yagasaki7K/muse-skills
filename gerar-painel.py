#!/usr/bin/env python3
"""Gera o index.html estático do Painel de Skills a partir de inventory.json.

O visual é o porte fiel 1:1 do Space `painel-de-skills`
(client/src/theme.css + client/src/App.tsx): mesmos tokens claro/escuro,
Sora + IBM Plex Mono, raio de 14px, estrutura, textos e comportamento.
A única adaptação é o que era de servidor: favoritos e notas persistem em
localStorage (migrando a chave antiga `favs`) e o botão Reinventariar avisa
que o reinventário é feito pelo Muse, que atualiza este repositório.

Uso:
  python3 gerar-painel.py
      Lê inventory.json (dados traduzidos em PT-BR, no formato do painel)
      e escreve index.html com os dados embutidos.

  python3 gerar-painel.py --seed ~/workspace/ts-spaces/painel-de-skills/server/src/seed-data.ts
      Regenera inventory.json a partir do seed-data.ts do Space e depois
      gera o index.html. É o caminho para manter a paridade quando uma
      skill entrar ou sair: reinventariar no Space, atualizar o seed e
      rodar este comando.
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

TEMPLATE = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel de Skills</title>
<meta name="description" content="Painel visual de gerenciamento das skills instaladas do Muse, com inventário, categorias, saúde, busca, favoritos e notas.">
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

/* Tokens idênticos aos de client/src/theme.css do Space painel-de-skills. */
:root {
  color-scheme: light dark;
  --bg: #eef1f4;
  --surface: #ffffff;
  --surface-2: #e3e9ee;
  --text: #131a21;
  --dim: #5b6b7a;
  --border: #d3dde5;
  --accent: #0a7a5c;
  --on-accent: #ffffff;
  --green: #0a9d6e;
  --yellow: #b97e06;
  --orange: #c85a10;
  --red: #c62f3b;
  --star: #b97e06;
  --radius: 14px;
  --font-display: "Sora", system-ui, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, monospace;
  --space-surface: var(--surface);
  --space-surface-alt: var(--surface-2);
  --space-muted: var(--dim);
  --space-border: var(--border);
  --space-accent: var(--accent);
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #101418;
    --surface: #171d24;
    --surface-2: #232c36;
    --text: #e8eef4;
    --dim: #94a3b8;
    --border: #2b3644;
    --accent: #34d399;
    --on-accent: #052e21;
    --green: #34d399;
    --yellow: #fbbf24;
    --orange: #fb923c;
    --red: #f87171;
    --star: #facc15;
  }
}

/* Base equivalente ao preflight + @layer base do Space. */
*, ::before, ::after { box-sizing: border-box; border: 0 solid; }
html { line-height: 1.5; -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--bg); color: var(--text); font-family: system-ui, sans-serif; }
h2, h3, p, dl, dt, dd, ul, li { margin: 0; padding: 0; }
ul { list-style: none; }
a { color: inherit; text-decoration: inherit; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: transparent; padding: 0; }
button, [role="button"], select, summary, a[href],
input:not([type="checkbox"], [type="radio"]) { min-height: 2.25rem; cursor: pointer; }
input:not([type="checkbox"], [type="radio"]) { cursor: text; }
::placeholder { color: var(--dim); opacity: 1; }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border-width: 0; }

main { margin-inline: auto; width: 100%; max-width: 72rem; padding-inline: 1rem; padding-bottom: 2.5rem; }

/* Estatísticas */
.stats { padding-top: 1.25rem; }
.stats-row { display: flex; flex-wrap: wrap; align-items: flex-end; column-gap: 2rem; row-gap: 1rem; }
.big-number { font-family: var(--font-display); font-size: 3.75rem; font-weight: 800; line-height: 1; letter-spacing: -0.025em; }
.big-label { margin-top: 0.25rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--dim); }
.stats-dl { display: flex; flex-wrap: wrap; column-gap: 1.75rem; row-gap: 0.75rem; padding-bottom: 0.25rem; }
.stats-dl dt { font-size: 0.75rem; line-height: 1rem; color: var(--dim); }
.stats-dl dd { font-family: var(--font-display); font-size: 1.5rem; line-height: 2rem; font-weight: 700; }
.refresh-wrap { margin-left: auto; padding-bottom: 0.25rem; }
.btn-accent { border-radius: 9999px; background: var(--accent); color: var(--on-accent); padding: 0.5rem 1rem; font-size: 0.875rem; line-height: 1.25rem; font-weight: 600; }
.btn-accent:disabled { opacity: 0.5; }

/* Barra de saúde */
.health { margin-top: 1.25rem; }
.health-bar { display: flex; height: 0.75rem; width: 100%; overflow: hidden; border-radius: 9999px; background: var(--surface-2); }
.health-chips { margin-top: 0.5rem; display: flex; flex-wrap: wrap; gap: 0.5rem; }
.health-chip { display: inline-flex; align-items: center; gap: 0.375rem; border-radius: 9999px; border: 1px solid var(--border); padding: 0.25rem 0.625rem; font-size: 0.75rem; line-height: 1rem; color: var(--dim); }
.health-chip[aria-pressed="true"] { border-color: var(--accent); background: var(--surface-2); font-weight: 600; color: var(--text); }
.health-dot { height: 0.5rem; width: 0.5rem; border-radius: 9999px; }
.inventory-line { margin-top: 0.75rem; font-size: 0.75rem; line-height: 1rem; color: var(--dim); }
.notice { margin-top: 0.5rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--dim); }

/* Busca e filtros */
.filters { margin-top: 1.5rem; }
.search { width: 100%; border-radius: var(--radius); border: 1px solid var(--border); background: var(--surface); padding: 0.75rem 1rem; font-size: 1rem; line-height: 1.5rem; outline: none; }
.search:focus { border-color: var(--accent); }
.source-row { margin-top: 0.75rem; display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
.source-pill { border-radius: 9999px; padding: 0.375rem 0.875rem; font-size: 0.875rem; line-height: 1.25rem; border: 1px solid var(--border); background: var(--surface); color: var(--dim); }
.source-pill[aria-pressed="true"] { background: var(--accent); border-color: transparent; font-weight: 600; color: var(--on-accent); }
.sort-label { margin-left: auto; display: flex; align-items: center; gap: 0.5rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--dim); }
.sort-select { border-radius: 0.5rem; border: 1px solid var(--border); background: var(--surface); padding: 0.375rem 0.5rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--text); }
.category-row { margin-top: 0.5rem; display: flex; flex-wrap: wrap; gap: 0.375rem; }
.category-chip { border-radius: 9999px; padding: 0.25rem 0.625rem; font-size: 0.75rem; line-height: 1rem; color: var(--dim); text-underline-offset: 2px; }
.category-chip:hover { text-decoration: underline; }
.category-chip[aria-pressed="true"] { background: var(--surface-2); font-weight: 600; color: var(--text); }
.category-chip[aria-pressed="true"]:hover { text-decoration: none; }

/* Lista */
.list { margin-top: 1.25rem; }
.count-line { margin-bottom: 0.75rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--dim); }
.clear-filters { margin-left: 0.5rem; font-weight: 600; color: var(--accent); text-underline-offset: 2px; }
.clear-filters:hover { text-decoration: underline; }
.empty { padding-block: 2rem; text-align: center; color: var(--dim); }
.grid { display: grid; grid-template-columns: repeat(1, minmax(0, 1fr)); gap: 0.75rem; }
@media (min-width: 48rem) { .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 80rem) { .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }

/* Card */
.card { display: flex; flex-direction: column; border-radius: var(--radius); border: 1px solid var(--border); background: var(--surface); padding: 1rem; }
.card-head { display: flex; align-items: flex-start; gap: 0.5rem; }
.card-dot { margin-top: 0.375rem; height: 0.625rem; width: 0.625rem; flex-shrink: 0; border-radius: 9999px; }
.card-name { min-width: 0; flex: 1; overflow-wrap: break-word; font-family: var(--font-mono); font-size: 15px; font-weight: 600; line-height: 1.375; }
.card-name a { text-decoration: underline; text-decoration-color: var(--border); text-underline-offset: 4px; }
.card-name a:hover { text-decoration-color: var(--accent); }
.star { flex-shrink: 0; border-radius: 9999px; padding-inline: 0.5rem; font-size: 1.25rem; line-height: 1; }
.star:disabled { opacity: 0.5; }
.tags { margin-top: 0.5rem; display: flex; flex-wrap: wrap; gap: 0.375rem; font-size: 11px; }
.tag { border-radius: 9999px; background: var(--surface-2); padding: 0.125rem 0.5rem; }
.tag-health { font-weight: 600; }
.description { margin-top: 0.625rem; font-size: 0.875rem; line-height: 1.625; }
.description-original { margin-top: 0.25rem; font-size: 0.75rem; line-height: 1.625; color: var(--dim); overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.health-reason { margin-top: 0.5rem; font-size: 0.75rem; line-height: 1.625; }
.meta { margin-top: 0.75rem; font-family: var(--font-mono); font-size: 11px; line-height: 1.625; color: var(--dim); }
.example { margin-top: 0.75rem; display: flex; align-items: center; gap: 0.5rem; border-radius: 0.5rem; background: var(--surface-2); padding: 0.5rem 0.75rem; }
.example code { min-width: 0; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--font-mono); font-size: 0.75rem; line-height: 1rem; }
.copy-btn { flex-shrink: 0; border-radius: 9999px; background: var(--surface); padding: 0.25rem 0.75rem; font-size: 0.75rem; line-height: 1rem; font-weight: 600; }
.note-area { margin-top: 0.75rem; }
.note-textarea { width: 100%; border-radius: 0.5rem; border: 1px solid var(--border); background: var(--bg); padding: 0.5rem 0.75rem; font-size: 0.875rem; line-height: 1.25rem; outline: none; resize: vertical; }
.note-textarea:focus { border-color: var(--accent); }
.note-actions { margin-top: 0.5rem; display: flex; gap: 0.5rem; }
.note-save { border-radius: 9999px; background: var(--accent); color: var(--on-accent); padding: 0.375rem 0.875rem; font-size: 0.75rem; line-height: 1rem; font-weight: 600; }
.note-save:disabled { opacity: 0.5; }
.note-cancel { border-radius: 9999px; border: 1px solid var(--border); padding: 0.375rem 0.875rem; font-size: 0.75rem; line-height: 1rem; }
.note-view { width: 100%; border-radius: 0.5rem; border: 1px dashed var(--border); padding: 0.5rem 0.75rem; text-align: left; font-size: 0.875rem; line-height: 1.25rem; }
.note-view .note-prefix { color: var(--dim); }
.note-add { font-size: 0.75rem; line-height: 1rem; font-weight: 600; color: var(--dim); text-underline-offset: 2px; }
.note-add:hover { text-decoration: underline; }
.card-error { margin-top: 0.5rem; font-size: 0.75rem; line-height: 1rem; color: var(--red); }

/* Rodapé */
footer { margin-top: 2.5rem; display: grid; grid-template-columns: repeat(1, minmax(0, 1fr)); gap: 1.5rem; border-top: 1px solid var(--border); padding-top: 1.5rem; }
@media (min-width: 48rem) { footer { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
footer h2 { font-family: var(--font-display); font-size: 1rem; line-height: 1.5rem; font-weight: 700; }
.footer-text { margin-top: 0.5rem; font-size: 0.875rem; line-height: 1.25rem; color: var(--dim); }
.overlap-list { margin-top: 0.5rem; }
.overlap-list li { border-radius: 0.5rem; background: var(--surface); padding: 0.75rem; font-family: var(--font-mono); font-size: 0.75rem; line-height: 1rem; }
.overlap-list li + li { margin-top: 0.5rem; }
.footer-note { margin-top: 0.5rem; font-size: 0.75rem; line-height: 1rem; color: var(--dim); }
.extras { margin-top: 0.5rem; font-size: 0.875rem; line-height: 1.25rem; }
.extras > div + div { margin-top: 0.75rem; }
.extras dt { color: var(--dim); }
.extras dd { margin-top: 0.125rem; font-family: var(--font-mono); font-size: 0.75rem; line-height: 1rem; }
</style>
</head>
<body>
<main id="app"></main>
<script>
"use strict";
/* Dados do inventário (traduzidos em PT-BR), embutidos por gerar-painel.py
   a partir de inventory.json — os mesmos que o Space painel-de-skills exibe. */
const PANEL = __PANEL_DATA__;

const HEALTH_LABEL = { green: "Saudável", yellow: "Atenção", orange: "Problema", red: "Crítica" };
const HEALTH_COLOR = { green: "var(--green)", yellow: "var(--yellow)", orange: "var(--orange)", red: "var(--red)" };
const HEALTH_ORDER = ["green", "yellow", "orange", "red"];

/* Favoritos e notas: tudo que precisa salvar vive no localStorage. */
const PREFS_KEY = "painel-de-skills:prefs";
function loadPrefs() {
  let prefs = {};
  try { prefs = JSON.parse(localStorage.getItem(PREFS_KEY) || "{}") || {}; } catch { prefs = {}; }
  /* Migra a chave `favs` da versão anterior do HTML, sem perder favoritos. */
  try {
    const legacy = JSON.parse(localStorage.getItem("favs") || "null");
    if (legacy && typeof legacy === "object") {
      for (const [name, fav] of Object.entries(legacy)) {
        if (fav && !(prefs[name] && prefs[name].favorite)) {
          prefs[name] = { favorite: true, note: (prefs[name] && prefs[name].note) || "" };
        }
      }
      localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
      localStorage.removeItem("favs");
    }
  } catch { /* mantém o que já tinha */ }
  return prefs;
}
let prefs = loadPrefs();
function savePrefs() {
  try { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); return true; }
  catch { return false; }
}
function prefOf(name) { return prefs[name] || { favorite: false, note: "" }; }

const state = {
  search: "", source: "all", category: "all", health: "all",
  sort: "custom-first", notice: "",
  editingNote: null, noteDraft: "", cardError: {},
};
let copiedName = null;
let copiedTimer = null;

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  return (bytes / 1024).toFixed(1).replace(".", ",") + " KB";
}
function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
  }).format(d);
}
function esc(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function skillsWithPrefs() {
  return PANEL.skills.map((s) => {
    const pref = prefOf(s.name);
    return { ...s, favorite: !!pref.favorite, note: pref.note || "" };
  });
}

function visibleSkills(skills) {
  const q = state.search.trim().toLowerCase();
  const filtered = skills.filter((s) => {
    if (state.source === "custom" && s.sourceType !== "custom") return false;
    if (state.source === "system" && s.sourceType !== "system") return false;
    if (state.source === "favorites" && !s.favorite) return false;
    if (state.category !== "all" && s.category !== state.category) return false;
    if (state.health !== "all" && s.health !== state.health) return false;
    if (!q) return true;
    const haystack = [s.name, s.descriptionPt, s.descriptionOriginal || "", s.category, s.note]
      .join(" ").toLowerCase();
    return q.split(/\s+/).every((word) => haystack.includes(word));
  });
  const byName = (a, b) => a.name.localeCompare(b.name, "pt-BR");
  if (state.sort === "name") filtered.sort(byName);
  else if (state.sort === "size") filtered.sort((a, b) => b.skillMdBytes - a.skillMdBytes || byName(a, b));
  else filtered.sort((a, b) =>
    Number(b.favorite) - Number(a.favorite) ||
    Number(b.sourceType === "custom") - Number(a.sourceType === "custom") ||
    a.category.localeCompare(b.category, "pt-BR") ||
    byName(a, b));
  return filtered;
}

function skillCard(skill) {
  const example = "Use a skill $" + skill.name + " para me ajudar com isso.";
  const meta = ["SKILL.md " + formatBytes(skill.skillMdBytes)];
  if (skill.hasScripts) meta.push("com scripts");
  if (skill.hasReferences) meta.push("com referências");
  if (skill.hasTemplates) meta.push("com modelos");
  if (skill.mentionsKeyOrPayment) meta.push("menciona chave/pagamento");
  meta.push("uso desconhecido");

  let noteHtml;
  if (state.editingNote === skill.name) {
    noteHtml =
      '<div><label class="sr-only" for="nota-' + esc(skill.name) + '">Nota pessoal de ' + esc(skill.name) + "</label>" +
      '<textarea class="note-textarea" id="nota-' + esc(skill.name) + '" rows="2" maxlength="500" placeholder="Sua nota sobre esta skill…">' +
      esc(state.noteDraft) + "</textarea>" +
      '<div class="note-actions">' +
      '<button type="button" class="note-save" data-action="save-note" data-name="' + esc(skill.name) + '">Salvar nota</button>' +
      '<button type="button" class="note-cancel" data-action="cancel-note" data-name="' + esc(skill.name) + '">Cancelar</button>' +
      "</div></div>";
  } else if (skill.note) {
    noteHtml =
      '<button type="button" class="note-view" data-action="edit-note" data-name="' + esc(skill.name) +
      '" aria-label="Editar nota de ' + esc(skill.name) + '"><span class="note-prefix">Nota: </span>' +
      esc(skill.note) + "</button>";
  } else {
    noteHtml =
      '<button type="button" class="note-add" data-action="edit-note" data-name="' + esc(skill.name) +
      '" aria-label="Adicionar nota a ' + esc(skill.name) + '">+ Adicionar nota</button>';
  }

  return '<li class="card">' +
    '<div class="card-head">' +
      '<span class="card-dot" style="background:' + HEALTH_COLOR[skill.health] + '" role="img" aria-label="Saúde: ' + HEALTH_LABEL[skill.health] + '"></span>' +
      '<h3 class="card-name">' +
        (skill.sourceUrl
          ? '<a href="' + esc(skill.sourceUrl) + '" target="_blank" rel="noreferrer" aria-label="' + esc(skill.name) + ' (abrir repositório original)">' + esc(skill.name) + "</a>"
          : esc(skill.name)) +
      "</h3>" +
      '<button type="button" class="star" data-action="favorite" data-name="' + esc(skill.name) +
        '" aria-pressed="' + skill.favorite + '" aria-label="' +
        (skill.favorite ? "Desfavoritar " : "Favoritar ") + esc(skill.name) +
        '" style="color:' + (skill.favorite ? "var(--star)" : "var(--dim)") + '">' +
        (skill.favorite ? "★" : "☆") + "</button>" +
    "</div>" +
    '<div class="tags">' +
      '<span class="tag">' + esc(skill.category) + "</span>" +
      '<span class="tag">' + (skill.sourceType === "custom" ? "Customizada" : "Do sistema") + "</span>" +
      '<span class="tag tag-health" style="color:' + HEALTH_COLOR[skill.health] + '">' + HEALTH_LABEL[skill.health] + "</span>" +
    "</div>" +
    '<p class="description">' + esc(skill.descriptionPt) + "</p>" +
    (skill.descriptionOriginal && skill.descriptionOriginal !== skill.descriptionPt
      ? '<p class="description-original">' + esc(skill.descriptionOriginal) + "</p>" : "") +
    skill.healthReasons.map((reason) =>
      '<p class="health-reason" style="color:' + HEALTH_COLOR[skill.health] + '">' + esc(reason) + "</p>").join("") +
    '<p class="meta">' + esc(meta.join(" · ")) +
      (skill.modifiedAt ? " · alterada em " + esc(formatDate(skill.modifiedAt)) : "") + "</p>" +
    '<div class="example"><code>' + esc(example) + "</code>" +
      '<button type="button" class="copy-btn" data-action="copy" data-name="' + esc(skill.name) +
      '" aria-label="Copiar exemplo de chamada de ' + esc(skill.name) + '">' +
      (copiedName === skill.name ? "Copiado ✓" : "Copiar") + "</button></div>" +
    '<div class="note-area">' + noteHtml +
      (state.cardError[skill.name]
        ? '<p role="alert" class="card-error">' + esc(state.cardError[skill.name]) + "</p>" : "") +
    "</div></li>";
}

function extraRow(label, items) {
  return "<div><dt>" + esc(label) + " · " + items.length + "</dt>" +
    "<dd>" + (items.length === 0 ? "nenhum" : esc(items.join("  ·  "))) + "</dd></div>";
}

function render() {
  const skills = skillsWithPrefs();
  const byHealth = { green: 0, yellow: 0, orange: 0, red: 0 };
  let custom = 0, favorites = 0;
  for (const s of skills) {
    byHealth[s.health] += 1;
    if (s.sourceType === "custom") custom += 1;
    if (s.favorite) favorites += 1;
  }
  const total = skills.length;
  const counts = new Map();
  for (const s of skills) counts.set(s.category, (counts.get(s.category) || 0) + 1);
  const categories = [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "pt-BR"));
  const visible = visibleSkills(skills);
  const hasFilters = state.search !== "" || state.source !== "all" ||
    state.category !== "all" || state.health !== "all";

  const healthBar = HEALTH_ORDER.filter((h) => byHealth[h] > 0).map((h) =>
    '<div style="width:' + (byHealth[h] / Math.max(total, 1)) * 100 + "%;background:" + HEALTH_COLOR[h] + '"></div>'
  ).join("");
  const healthChips = HEALTH_ORDER.map((h) =>
    '<button type="button" class="health-chip" data-action="health" data-value="' + h +
    '" aria-pressed="' + (state.health === h) + '">' +
    '<span class="health-dot" style="background:' + HEALTH_COLOR[h] + '" aria-hidden="true"></span>' +
    HEALTH_LABEL[h] + " · " + byHealth[h] + "</button>"
  ).join("");
  const sourcePills = [["all", "Todas"], ["custom", "Customizadas"], ["system", "Do sistema"], ["favorites", "★ Favoritas"]]
    .map(([value, label]) =>
      '<button type="button" class="source-pill" data-action="source" data-value="' + value +
      '" aria-pressed="' + (state.source === value) + '">' + label + "</button>"
    ).join("");
  const categoryChips =
    '<button type="button" class="category-chip" data-action="category" data-value="all" aria-pressed="' +
      (state.category === "all") + '">Todas as categorias</button>' +
    categories.map(([name, count]) =>
      '<button type="button" class="category-chip" data-action="category" data-value="' + esc(name) +
      '" aria-pressed="' + (state.category === name) + '">' + esc(name) + " · " + count + "</button>"
    ).join("");

  let listHtml;
  if (total === 0) {
    listHtml = '<div class="empty"><p>Nenhuma skill no inventário ainda.</p></div>';
  } else {
    listHtml =
      '<p class="count-line" role="status">' +
        (visible.length === total ? total + " skills" : visible.length + " de " + total + " skills") +
        (hasFilters ? '<button type="button" class="clear-filters" data-action="clear-filters">Limpar filtros</button>' : "") +
      "</p>" +
      (visible.length === 0
        ? '<p class="empty">Nenhuma skill bate com essa busca e esses filtros.</p>'
        : '<ul class="grid">' + visible.map(skillCard).join("") + "</ul>");
  }

  const overlaps = PANEL.overlaps || [];
  const footerHtml =
    "<footer>" +
    '<section aria-label="Sobreposições de função"><h2>Sobreposições de função</h2>' +
      (overlaps.length === 0
        ? '<p class="footer-text">Nenhum grupo de skills com função sobreposta foi detectado na última varredura.</p>'
        : '<ul class="overlap-list">' + overlaps.map((group) =>
            "<li>" + esc(typeof group === "string" ? group : JSON.stringify(group)) + "</li>").join("") + "</ul>") +
      '<p class="footer-note">Grupos candidatos para você confirmar na mão — nada é removido automaticamente.</p></section>' +
    '<section aria-label="Inventário extra"><h2>Inventário extra</h2><dl class="extras">' +
      extraRow("Projetos Git", PANEL.extras.gitProjects) +
      extraRow("Tarefas agendadas", PANEL.extras.cronJobs) +
      extraRow("Arquivos de regra globais", PANEL.extras.globalRuleFiles) +
      '</dl><p class="footer-note">Só nomes e quantidades — o conteúdo desses arquivos não é lido pelo painel.</p></section>' +
    "</footer>";

  document.getElementById("app").innerHTML =
    '<section class="stats" aria-label="Resumo do inventário">' +
      '<div class="stats-row">' +
        '<div><p class="big-number">' + total + '</p><p class="big-label">skills instaladas</p></div>' +
        '<dl class="stats-dl">' +
          "<div><dt>Customizadas</dt><dd>" + custom + "</dd></div>" +
          "<div><dt>Do sistema</dt><dd>" + (total - custom) + "</dd></div>" +
          "<div><dt>Favoritas</dt><dd>" + favorites + "</dd></div>" +
          "<div><dt>Sobreposições</dt><dd>" + overlaps.length + "</dd></div>" +
        "</dl>" +
        '<div class="refresh-wrap"><button type="button" class="btn-accent" data-action="refresh">Reinventariar</button></div>' +
      "</div>" +
      '<div class="health">' +
        '<div class="health-bar" role="img" aria-label="Saúde: ' + byHealth.green + " saudáveis, " +
          byHealth.yellow + " em atenção, " + byHealth.orange + " com problema, " +
          byHealth.red + ' críticas">' + healthBar + "</div>" +
        '<div class="health-chips">' + healthChips + "</div>" +
      "</div>" +
      '<p class="inventory-line">Inventário de ' + esc(formatDate(PANEL.generatedAt)) +
        (PANEL.lastChangeSummary ? " · " + esc(PANEL.lastChangeSummary) : "") + "</p>" +
      (state.notice ? '<p role="status" class="notice">' + esc(state.notice) + "</p>" : "") +
    "</section>" +
    '<section class="filters" aria-label="Busca e filtros">' +
      '<label class="sr-only" for="busca">Buscar skill por nome ou descrição</label>' +
      '<input id="busca" class="search" type="search" placeholder="Buscar por nome ou descrição…" value="' + esc(state.search) + '">' +
      '<div class="source-row">' + sourcePills +
        '<label class="sort-label">Ordenar' +
          '<select class="sort-select" id="ordenar" aria-label="Ordenar skills">' +
            '<option value="custom-first"' + (state.sort === "custom-first" ? " selected" : "") + ">Favoritas e customizadas</option>" +
            '<option value="name"' + (state.sort === "name" ? " selected" : "") + ">Nome (A–Z)</option>" +
            '<option value="size"' + (state.sort === "size" ? " selected" : "") + ">Maior arquivo</option>" +
          "</select></label></div>" +
      '<div class="category-row" aria-label="Filtrar por categoria">' + categoryChips + "</div>" +
    "</section>" +
    '<section class="list" aria-label="Skills">' + listHtml + "</section>" +
    footerHtml;

  const search = document.getElementById("busca");
  search.addEventListener("input", () => {
    state.search = search.value;
    const pos = search.selectionStart;
    render();
    const next = document.getElementById("busca");
    next.focus();
    try { next.setSelectionRange(pos, pos); } catch { /* type=search em alguns navegadores */ }
  });
  document.getElementById("ordenar").addEventListener("change", (e) => {
    state.sort = e.target.value;
    render();
  });
  if (state.editingNote) {
    const textarea = document.getElementById("nota-" + state.editingNote);
    if (textarea) {
      textarea.addEventListener("input", () => { state.noteDraft = textarea.value; });
      if (document.activeElement !== textarea && state.focusNote) {
        textarea.focus();
        state.focusNote = false;
      }
    }
  }
}

async function copyExample(name) {
  const example = "Use a skill $" + name + " para me ajudar com isso.";
  try {
    await navigator.clipboard.writeText(example);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = example;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
  copiedName = name;
  render();
  window.clearTimeout(copiedTimer);
  copiedTimer = window.setTimeout(() => { copiedName = null; render(); }, 2000);
}

document.getElementById("app").addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const action = button.dataset.action;
  const name = button.dataset.name;
  if (action === "refresh") {
    state.notice = "O reinventário é feito pelo Muse: peça no chat e ele atualiza este repositório com o novo inventário.";
    render();
  } else if (action === "health") {
    state.health = state.health === button.dataset.value ? "all" : button.dataset.value;
    render();
  } else if (action === "source") {
    state.source = button.dataset.value;
    render();
  } else if (action === "category") {
    state.category = state.category === button.dataset.value ? "all" : button.dataset.value;
    render();
  } else if (action === "clear-filters") {
    state.search = ""; state.source = "all"; state.category = "all"; state.health = "all";
    render();
  } else if (action === "favorite") {
    const pref = prefOf(name);
    prefs[name] = { favorite: !pref.favorite, note: pref.note || "" };
    if (!savePrefs()) state.cardError[name] = "Não consegui salvar o favorito.";
    else delete state.cardError[name];
    render();
  } else if (action === "copy") {
    copyExample(name);
  } else if (action === "edit-note") {
    state.editingNote = name;
    state.noteDraft = prefOf(name).note || "";
    state.focusNote = true;
    render();
  } else if (action === "cancel-note") {
    state.editingNote = null;
    state.noteDraft = "";
    render();
  } else if (action === "save-note") {
    const pref = prefOf(name);
    prefs[name] = { favorite: !!pref.favorite, note: state.noteDraft.trim() };
    if (!savePrefs()) {
      state.cardError[name] = "Não consegui salvar a nota.";
    } else {
      delete state.cardError[name];
      state.editingNote = null;
      state.noteDraft = "";
    }
    render();
  }
});

render();
</script>
</body>
</html>
"""


def panel_from_seed(seed_path: Path) -> dict:
    """Extrai SEED_META e SEED_SKILLS do seed-data.ts do Space."""
    text = seed_path.read_text(encoding="utf-8")

    def extract(name: str):
        match = re.search(
            rf"export const {name} = (\{{.*?\}}|\[.*?\]) as const;",
            text,
            re.DOTALL,
        )
        if not match:
            sys.exit(f"Não encontrei {name} em {seed_path}")
        return json.loads(match.group(1))

    meta = extract("SEED_META")
    skills = extract("SEED_SKILLS")
    return {
        "generatedAt": meta["generatedAt"],
        "lastChangeSummary": f"Inventário inicial com {len(skills)} skills.",
        "extras": meta["extras"],
        "overlaps": meta["overlaps"],
        "skills": skills,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seed",
        type=Path,
        help="seed-data.ts do Space: regenera inventory.json a partir dele",
    )
    args = parser.parse_args()

    inventory_path = HERE / "inventory.json"
    if args.seed:
        panel = panel_from_seed(args.seed)
        inventory_path.write_text(
            json.dumps(panel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"inventory.json regenerado: {len(panel['skills'])} skills")
    else:
        panel = json.loads(inventory_path.read_text(encoding="utf-8"))

    data = json.dumps(panel, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__PANEL_DATA__", data)
    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"index.html gerado: {len(panel['skills'])} skills, {len(html)} bytes")


if __name__ == "__main__":
    main()
