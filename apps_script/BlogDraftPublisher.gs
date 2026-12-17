/**
 * BlogDraftPublisher.gs (v1.0 · LitLab BlogDraft → GitHub PR 自动提审)
 * =======================================================================
 * 每 5 分钟轮询 Google Drive 近 24 小时内的私有 `BlogDraft_YYYY-MM-DD*` 文档：
 *   1. 拦截 PAT、Google API Key、私人邮箱、本地 Windows 路径与私有持仓表标识；
 *   2. 清洗 YAML Frontmatter 中的 Google Docs 智能引号（不触碰正文中文标点）；
 *   3. 校验正文长度 (>= 150 非空白字符)，跳过仍在流式写入的半成品；
 *   4. 基于 SHA-256 队列去重，gzip + base64 压缩后调用 GitHub `repository_dispatch`
 *      (`blog-draft-incoming`)，由 Actions 自动跑 `hugo --gc --minify` 并开 PR。
 */

const REPO_OWNER = 'PuddingTower';
const REPO_NAME = 'PuddingTower.github.io';
const DISPATCH_EVENT = 'blog-draft-incoming';
const DOC_PREFIX = 'BlogDraft_';
const DOC_TITLE_RE = /^BlogDraft_(\d{4}-\d{2}-\d{2})(?:[_-](.*))?$/;
const SECRET_RE = /(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,}|sk-(?:sp-)?[A-Za-z0-9\-_]{24,}|CandleLedger_PrivateWatch|private_watch_positions|[A-Za-z0-9._%+-]+@(?:gmail|qq|163|126|foxmail)\.com|[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+)/i;
const LOOKBACK_HOURS = 24;
const MAX_DISPATCH_PER_RUN = 3;
const MAX_REMEMBERED_HASHES = 60;
const MIN_BODY_CHARS = 150;

function setupAll() {
  bootstrapTokenFromDrive();
  installTrigger();
  syncBlogDraftsToGitHub();
  Logger.log('[setupAll] BlogDraftPublisher ready (5-minute trigger active).');
}

function readTokenFromFile_(file, name) {
  const cred = JSON.parse(file.getBlob().getDataAsString('UTF-8'));
  const token = String(cred.token || cred.github_token || cred.pat || '').trim();
  if (!token) {
    throw new Error('Token field missing in ' + name);
  }
  return token;
}

function listTokenCandidatesInDrive_() {
  const out = [];
  const seenIds = new Set();
  const pushFile = (f, label) => {
    const id = typeof f.getId === 'function' ? f.getId() : label + ':' + out.length;
    if (seenIds.has(id)) return;
    seenIds.add(id);
    out.push({ file: f, name: label });
  };

  const blogSpecific = DriveApp.getFilesByName('github_token_blog.json');
  while (blogSpecific.hasNext()) pushFile(blogSpecific.next(), 'github_token_blog.json');

  const folders = DriveApp.getFoldersByName('project_TrendTradingBacktest');
  while (folders.hasNext()) {
    const it = folders.next().getFilesByName('github_token_trend_trading_backtest.json');
    while (it.hasNext()) pushFile(it.next(), 'project_TrendTradingBacktest/github_token_trend_trading_backtest.json');
  }

  const anyTrend = DriveApp.getFilesByName('github_token_trend_trading_backtest.json');
  while (anyTrend.hasNext()) pushFile(anyTrend.next(), 'github_token_trend_trading_backtest.json');

  const rootPudding = DriveApp.getFilesByName('github_token_PuddingTower.json');
  while (rootPudding.hasNext()) pushFile(rootPudding.next(), 'github_token_PuddingTower.json');

  return out;
}

function verifyTokenRepoAccess_(token, sourceName) {
  const res = UrlFetchApp.fetch(`https://api.github.com/repos/${REPO_OWNER}/${REPO_NAME}`, {
    method: 'get',
    headers: {
      Authorization: 'Bearer ' + token,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'BlogDraftPublisher/1.0',
    },
    muteHttpExceptions: true,
  });
  if (res.getResponseCode() !== 200) {
    return { ok: false, reason: 'HTTP ' + res.getResponseCode() };
  }
  const repo = JSON.parse(res.getContentText());
  if (!repo.permissions || !repo.permissions.push) {
    return { ok: false, reason: 'lacks push permission on ' + REPO_OWNER + '/' + REPO_NAME };
  }
  return { ok: true, sourceName };
}

function bootstrapTokenFromDrive() {
  const props = PropertiesService.getScriptProperties();
  const candidates = listTokenCandidatesInDrive_();
  if (!candidates.length) {
    throw new Error('Could not find github_token_blog.json, github_token_trend_trading_backtest.json, or github_token_PuddingTower.json in Google Drive.');
  }
  const errors = [];
  for (const cand of candidates) {
    try {
      const token = readTokenFromFile_(cand.file, cand.name);
      const check = verifyTokenRepoAccess_(token, cand.name);
      if (check.ok) {
        props.setProperties({ GITHUB_TOKEN: token, GITHUB_TOKEN_SOURCE: cand.name });
        Logger.log('[bootstrapTokenFromDrive] Verified push access via ' + cand.name + ' and stored GITHUB_TOKEN.');
        return;
      }
      errors.push(cand.name + ': ' + check.reason);
    } catch (err) {
      errors.push(cand.name + ': ' + err);
    }
  }
  throw new Error('No candidate Drive token passed repo check: ' + errors.join(' | '));
}

function installTrigger() {
  const triggers = ScriptApp.getProjectTriggers();
  for (const t of triggers) {
    if (t.getHandlerFunction() === 'syncBlogDraftsToGitHub') {
      ScriptApp.deleteTrigger(t);
    }
  }
  ScriptApp.newTrigger('syncBlogDraftsToGitHub')
    .timeBased()
    .everyMinutes(5)
    .create();
  Logger.log('[installTrigger] Installed 5-minute trigger for syncBlogDraftsToGitHub.');
}

function resetLastHash() {
  const props = PropertiesService.getScriptProperties();
  props.deleteProperty('LAST_DISPATCHED_HASH');
  props.deleteProperty('DISPATCHED_HASH_QUEUE');
  Logger.log('[resetLastHash] Cleared dispatch history.');
}

function normalizeYamlQuotes_(yamlText) {
  return String(yamlText || '')
    .replace(/[\u201c\u201d]/g, '"')
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/\u00a0/g, ' ');
}

function stripQuotes_(val) {
  const s = String(val || '').trim();
  if (s.length >= 2 && ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'")))) {
    return s.slice(1, -1).trim();
  }
  return s;
}

function normalizeLineBreaks_(rawText) {
  return String(rawText || '')
    .replace(/^\uFEFF/, '')
    .replace(/\r\n/g, '\n')
    .replace(/[\r\u000b\u000c\u0085\u2028\u2029]/g, '\n');
}

function stripOuterFenceIfFrontmatter_(text) {
  const trimmed = normalizeLineBreaks_(text).trim();
  const fenceMatch = trimmed.match(/^```(?:markdown|md|yaml)?[ \t]*\n([\s\S]*?)\n?```\s*$/i);
  if (fenceMatch && fenceMatch[1].trim().startsWith('---')) {
    return fenceMatch[1].trim();
  }
  return trimmed;
}

function hasFrontmatterDelimiters_(text) {
  const unwrapped = stripOuterFenceIfFrontmatter_(text);
  return /^---\s*\n[\s\S]*?\n---(?:\s*\n|$)/.test(unwrapped);
}

function readGoogleDocText_(docId) {
  const bodyText = normalizeLineBreaks_(DocumentApp.openById(docId).getBody().getText() || '');
  if (hasFrontmatterDelimiters_(bodyText)) {
    return bodyText;
  }
  // Fallback: Google Docs may render '---' as HorizontalRule (empty in getText()) or store tabs;
  // plain-text Drive export preserves literal '---' lines and uses the already-authorized OAuth token.
  const exportUrl = 'https://docs.google.com/document/d/' + docId + '/export?format=txt';
  const resp = UrlFetchApp.fetch(exportUrl, {
    method: 'get',
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() },
    muteHttpExceptions: true,
  });
  if (resp.getResponseCode() === 200) {
    const exported = normalizeLineBreaks_(resp.getContentText('UTF-8') || '');
    if (exported.trim()) {
      Logger.log('[sync] Used Drive plain-text export fallback for doc ' + docId);
      return exported;
    }
  }
  return bodyText;
}

function extractMarkdownDraft(rawText, docTitle) {
  const text = stripOuterFenceIfFrontmatter_(rawText);
  const fmMatch = text.match(/^---\s*\n([\s\S]*?)\n---\s*(?:\n([\s\S]*))?$/);
  if (!fmMatch) {
    throw new Error('Missing YAML frontmatter delimited by ---.');
  }

  const rawYaml = normalizeYamlQuotes_(fmMatch[1]);
  const body = String(fmMatch[2] || '').trim();
  if (body.replace(/\s+/g, '').length < MIN_BODY_CHARS) {
    throw new Error('Draft body too short (< ' + MIN_BODY_CHARS + ' non-whitespace chars).');
  }

  let title = '';
  let yamlDate = '';
  let slug = '';
  for (const line of rawYaml.split('\n')) {
    if (!line.trim() || /^\s/.test(line) || !line.includes(':')) continue;
    const idx = line.indexOf(':');
    const k = line.slice(0, idx).trim();
    const v = stripQuotes_(line.slice(idx + 1));
    if (k === 'title') title = v;
    else if (k === 'date') yamlDate = v.slice(0, 10);
    else if (k === 'slug') slug = v;
  }

  if (!title) {
    throw new Error('YAML frontmatter missing non-empty title.');
  }

  const titleMatch = String(docTitle || '').match(DOC_TITLE_RE);
  const titleDate = titleMatch ? titleMatch[1] : '';
  const postDate = /^\d{4}-\d{2}-\d{2}$/.test(yamlDate) ? yamlDate : titleDate;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(postDate)) {
    throw new Error('Invalid or missing YYYY-MM-DD date in frontmatter/title.');
  }

  const cleanMarkdown = '---\n' + rawYaml + '\n---\n\n' + body + '\n';
  return {
    date: postDate,
    slug: slug,
    title: title,
    markdown: cleanMarkdown,
  };
}

function sha256Hex(str) {
  const bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, str, Utilities.Charset.UTF_8);
  return bytes.map((b) => ('0' + ((b + 256) % 256).toString(16)).slice(-2)).join('');
}

function loadHashQueue(props) {
  const raw = props.getProperty('DISPATCHED_HASH_QUEUE');
  let arr = [];
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) arr = parsed;
    } catch (_) {}
  }
  const legacy = props.getProperty('LAST_DISPATCHED_HASH');
  if (legacy && !arr.includes(legacy)) {
    arr.push(legacy);
  }
  return arr.slice(-MAX_REMEMBERED_HASHES);
}

function saveHashQueue(props, arr, meta) {
  const trimmed = arr.slice(-MAX_REMEMBERED_HASHES);
  props.setProperties({
    DISPATCHED_HASH_QUEUE: JSON.stringify(trimmed),
    LAST_DISPATCHED_HASH: meta.hash,
    LAST_DISPATCHED_DATE: meta.date,
    LAST_DISPATCHED_DOC: meta.docTitle,
    LAST_DISPATCHED_AT: new Date().toISOString(),
  });
}

function postDispatch_(token, payloadJson) {
  const url = `https://api.github.com/repos/${REPO_OWNER}/${REPO_NAME}/dispatches`;
  return UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: {
      Authorization: 'Bearer ' + token,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'BlogDraftPublisher/1.0',
    },
    payload: payloadJson,
    muteHttpExceptions: true,
  });
}

function syncBlogDraftsToGitHub() {
  const props = PropertiesService.getScriptProperties();
  let token = props.getProperty('GITHUB_TOKEN');
  if (!token) {
    throw new Error('GITHUB_TOKEN missing in ScriptProperties. Run setupAll() once first.');
  }

  const cutoffMs = Date.now() - LOOKBACK_HOURS * 3600 * 1000;
  const query = "mimeType = 'application/vnd.google-apps.document' and title contains '" + DOC_PREFIX + "' and trashed = false";
  const files = DriveApp.searchFiles(query);
  const candidates = [];
  while (files.hasNext()) {
    const f = files.next();
    const title = f.getName() || '';
    if (!DOC_TITLE_RE.test(title)) continue;
    const updatedMs = f.getLastUpdated().getTime();
    if (updatedMs >= cutoffMs) {
      candidates.push({ file: f, title: title, updatedMs: updatedMs });
    }
  }

  if (!candidates.length) {
    Logger.log('[sync] No recent BlogDraft_* docs within ' + LOOKBACK_HOURS + 'h.');
    return { scanned: 0, dispatched: 0 };
  }

  candidates.sort((a, b) => a.updatedMs - b.updatedMs);

  const hashQueue = loadHashQueue(props);
  let dispatched = 0;

  for (const cand of candidates) {
    if (dispatched >= MAX_DISPATCH_PER_RUN) break;
    const docId = cand.file.getId();
    const docTitle = cand.title;

    let bodyText = '';
    try {
      bodyText = readGoogleDocText_(docId);
    } catch (err) {
      Logger.log('[sync] Skip unreadable doc ' + docTitle + ': ' + err);
      continue;
    }
    if (!bodyText.trim()) {
      Logger.log('[sync] Skip empty doc: ' + docTitle);
      continue;
    }
    if (SECRET_RE.test(bodyText) || SECRET_RE.test(docTitle)) {
      Logger.log('[security] Refused doc containing secret/private marker: ' + docTitle);
      continue;
    }

    let draft;
    try {
      draft = extractMarkdownDraft(bodyText, docTitle);
    } catch (err) {
      Logger.log('[sync] Skip incomplete/invalid draft in ' + docTitle + ': ' + err);
      continue;
    }

    const payloadObj = {
      date: draft.date,
      slug: draft.slug,
      title: draft.title,
      doc_id: docId,
      doc_title: docTitle,
      markdown: draft.markdown,
    };
    const canonical = JSON.stringify(payloadObj);
    const hash = sha256Hex(canonical);
    if (hashQueue.includes(hash)) {
      continue;
    }

    const gzBlob = Utilities.gzip(Utilities.newBlob(canonical, 'application/json', 'draft.json'));
    const gzB64 = Utilities.base64Encode(gzBlob.getBytes());
    if (gzB64.length > 58000) {
      Logger.log('[sync] Skip oversized draft (' + gzB64.length + ' chars) in ' + docTitle);
      continue;
    }

    if (dispatched > 0) {
      Utilities.sleep(10000);
    }

    const payloadJson = JSON.stringify({
      event_type: DISPATCH_EVENT,
      client_payload: {
        date: draft.date,
        slug: draft.slug,
        doc_id: docId,
        doc_title: docTitle,
        sha256: hash,
        draft_gz_b64: gzB64,
      },
    });

    let resp = postDispatch_(token, payloadJson);
    let status = resp.getResponseCode();
    if (status === 403) {
      const tried = [props.getProperty('GITHUB_TOKEN_SOURCE') || 'cached_GITHUB_TOKEN'];
      const candidates = listTokenCandidatesInDrive_();
      for (const cand of candidates) {
        try {
          const altToken = readTokenFromFile_(cand.file, cand.name);
          if (!altToken || altToken === token) continue;
          tried.push(cand.name);
          const altResp = postDispatch_(altToken, payloadJson);
          if (altResp.getResponseCode() === 204) {
            token = altToken;
            props.setProperties({ GITHUB_TOKEN: altToken, GITHUB_TOKEN_SOURCE: cand.name });
            Logger.log('[sync] Switched to working dispatch token: ' + cand.name);
            resp = altResp;
            status = 204;
            break;
          }
          resp = altResp;
          status = altResp.getResponseCode();
        } catch (err) {
          tried.push(cand.name + '(' + err + ')');
        }
      }
      if (status !== 204) {
        throw new Error(
          'GitHub repository_dispatch failed (HTTP ' + status + ') across tokens [' +
            tried.join(', ') +
            ']. Ensure the PAT grants Contents: Read and write on ' +
            REPO_OWNER +
            '/' +
            REPO_NAME +
            '. Detail: ' +
            resp.getContentText().slice(0, 300)
        );
      }
    }
    if (status !== 204) {
      throw new Error('GitHub repository_dispatch failed for ' + docTitle + ': HTTP ' + status + ' ' + resp.getContentText().slice(0, 400));
    }

    hashQueue.push(hash);
    saveHashQueue(props, hashQueue, { hash: hash, date: draft.date, docTitle: docTitle });
    dispatched++;
    Logger.log('[sync] Dispatched ' + docTitle + ' (date=' + draft.date + ', gz_b64=' + gzB64.length + 'B, sha256=' + hash.slice(0, 12) + ') -> HTTP 204');
  }

  Logger.log('[sync] Cycle done. scanned=' + candidates.length + ', dispatched=' + dispatched);
  return { scanned: candidates.length, dispatched: dispatched };
}
