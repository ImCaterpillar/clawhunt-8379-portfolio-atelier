# -*- coding: utf-8 -*-
"""Automated Acceptance Rubric Scorer for Order #8379 (Sound Art Portfolio).

Launches an isolated local HTTP server on a random free port + Playwright headless
Chromium to execute real clicks, keyboard Esc, filtering, localStorage persistence,
form validation, responsive layout and quantitative DOM checks.

Usage:
  python -X utf8 03_acceptance_rubric/score_rubric.py --capture --log evidence/clean_verify.log
Exit code is 0 if and only if ALL rubric items PASS (100/100).
"""
import argparse
import functools
import http.server
import json
import re
import socket
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SOL = ROOT / "02_reference_solution"
INPUTS = ROOT / "01_task_and_materials" / "inputs"
EVIDENCE = ROOT / "evidence"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def py_filter(projects, category="all", year="all", tag=None, search=""):
    out = []
    for p in projects:
        if category != "all" and p["category"] != category:
            continue
        if year != "all" and str(p["year"]) != str(year):
            continue
        if tag and tag not in p["tags"]:
            continue
        if search:
            hay = " ".join([p["title"], p["en"], p["venue"], p["materials"], p["summary"], " ".join(p["tags"])]).lower()
            if search.lower() not in hay:
                continue
        out.append(p)
    return out


def visible_count(page):
    return page.locator(".project-card:visible").count()


def grid_count_text(page):
    txt = page.locator("#result-count").inner_text()
    m = re.search(r"显示\s*(\d+)\s*/\s*12", txt)
    return int(m.group(1)) if m else -1


def run(log_path=None, capture=False):
    t0 = time.time()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    projects = json.loads((INPUTS / "projects.json").read_text(encoding="utf-8"))
    rubric = json.loads((ROOT / "03_acceptance_rubric" / "rubric.json").read_text(encoding="utf-8"))
    res = {r["id"]: False for r in rubric}
    notes = []
    errors = []

    def check(cid, ok, note=""):
        res[cid] = bool(ok)
        notes.append(f"{'PASS' if ok else 'FAIL'} {cid} — {note}")

    html_src = (SOL / "index.html").read_text(encoding="utf-8")
    css_src = (SOL / "styles.css").read_text(encoding="utf-8")
    js_src = (SOL / "app.js").read_text(encoding="utf-8")
    all_code = html_src + "\n" + css_src + "\n" + js_src

    ext_urls = re.findall(r"(?:src|href)\s*=\s*[\"']https?://[^\"']+[\"']|@import\s+url\(|fonts\.googleapis|url\(\s*['\"]?https?://", all_code, flags=re.I)
    # SVG xmlns string is namespace identifier, not network fetch

    port = free_port()
    handler = functools.partial(QuietHandler, directory=str(SOL))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"

    pw = sync_playwright().start()
    browser = None
    try:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(base_url + "/index.html", timeout=15000)
        page.wait_for_selector(".project-card", timeout=10000)

        # V01
        bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        hero_txt = page.locator("#hero-title").inner_text()
        svg_cnt = page.locator(".hero-svg circle").count()
        check("V01", "e07a5f" in css_src.lower() and "#121110" in css_src.lower() and "18, 17, 16" in bg and "让空间" in hero_txt and "听见" in hero_txt and svg_cnt >= 3, f"bg={bg}, hero_ok={('让空间' in hero_txt)}, circles={svg_cnt}")

        # V02
        n_cards = page.locator(".project-card").count()
        n_svg = page.locator(".project-card svg.card-art path").count()
        ext_imgs = page.evaluate("Array.from(document.images).filter(i => i.src.startsWith('http')).length")
        check("V02", n_cards == 12 and n_svg >= 84 and ext_imgs == 0, f"cards={n_cards}, svg_paths={n_svg}, external_imgs={ext_imgs}")
        if capture:
            page.screenshot(path=str(EVIDENCE / "01_desktop_hero_and_works.png"), full_page=False)

        # V03 desktop layout
        ov = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        boxes = page.locator(".project-card").evaluate_all("els => els.slice(0,3).map(e => {const r=e.getBoundingClientRect(); return {top:r.top, left:r.left, right:r.right};})")
        same_row = len(boxes) == 3 and abs(boxes[0]["top"] - boxes[1]["top"]) < 3 and abs(boxes[1]["top"] - boxes[2]["top"]) < 3 and boxes[0]["right"] <= boxes[1]["left"]
        check("V03", (not ov) and same_row, f"horizontal_overflow={ov}, three_col_row={same_row}")

        # F01 category filter
        page.click('[data-category="声音装置"]')
        exp_sound = len(py_filter(projects, category="声音装置"))
        ids_shown = page.locator(".project-card").evaluate_all("els => els.map(e => e.dataset.projectId)")
        exp_ids = [p["id"] for p in py_filter(projects, category="声音装置")]
        check("F01", n_cards_shown(page) == exp_sound and sorted(ids_shown) == sorted(exp_ids), f"category=声音装置 count={exp_sound}")

        # Q01 quantitative consistency under combined filter + F02
        page.click('[data-category="all"]')
        page.select_option("#year-select", "2024")
        exp_2024 = len(py_filter(projects, year="2024"))
        c_dom = n_cards_shown(page)
        c_attr = int(page.get_attribute("#project-grid", "data-count"))
        c_txt = grid_count_text(page)
        # search keyword "黄铜" (materials)
        page.click("#reset-filters")
        page.fill("#search-input", "黄铜")
        exp_brass = len(py_filter(projects, search="黄铜"))
        brass_dom = n_cards_shown(page)
        brass_txt = grid_count_text(page)
        # multi condition year + category
        page.fill("#search-input", "")
        page.select_option("#year-select", "2025")
        page.click('[data-category="空间交互"]')
        exp_multi = len(py_filter(projects, category="空间交互", year="2025"))
        multi_dom = n_cards_shown(page)
        multi_txt = grid_count_text(page)
        check("Q01", c_dom == c_attr == c_txt == exp_2024 and brass_dom == brass_txt == exp_brass and multi_dom == multi_txt == exp_multi, f"2024={c_dom}/{exp_2024}, brass={brass_dom}/{exp_brass}, multi={multi_dom}/{exp_multi}")
        f02_data_ok = exp_brass >= 1 and exp_multi >= 1 and multi_dom == exp_multi and exp_2024 > 0
        # empty state + reset
        page.click('[data-category="all"]')
        page.fill("#search-input", "绝对不存在的词XYZ999")
        empty_visible = page.locator("#empty-state").is_visible()
        page.click("#reset-filters")
        after_reset = n_cards_shown(page)
        check("F02", f02_data_ok and empty_visible and after_reset == 12, f"data_ok={f02_data_ok}, empty_state={empty_visible}, after_reset={after_reset}")

        # Q02 sorting
        page.select_option("#sort-select", "year-asc")
        first_yr = page.locator(".project-card").first.get_attribute("data-year")
        last_yr = page.locator(".project-card").last.get_attribute("data-year")
        page.select_option("#sort-select", "year-desc")
        first_yr_d = page.locator(".project-card").first.get_attribute("data-year")
        check("Q02", first_yr == "2021" and last_yr == "2026" and first_yr_d == "2026", f"asc={first_yr}..{last_yr}, desc_first={first_yr_d}")

        # F03 tag cross filter
        page.click('[data-category="声音装置"]')
        shown_btns = page.locator(".tag-btn").evaluate_all("els => els.map(e => e.getAttribute('data-tag'))")
        tag_label = next(t for t in shown_btns if len(py_filter(projects, category="声音装置", tag=t)) > 0)
        tag_btn = page.locator(f'.tag-btn[data-tag="{tag_label}"]')
        tag_btn.click()
        exp_tag = len(py_filter(projects, category="声音装置", tag=tag_label))
        got_tag = n_cards_shown(page)
        tag_btn.click()
        after_untag = n_cards_shown(page)
        page.click('[data-category="all"]')
        check("F03", got_tag == exp_tag and after_untag == exp_sound, f"tag={tag_label}, cross={got_tag}/{exp_tag}")

        # Q03 tag counts accuracy
        tag_counts_ok = True
        checked_tags = 0
        for btn in page.locator(".tag-btn").all():
            t = btn.get_attribute("data-tag")
            txt = btn.inner_text()
            expected_n = sum(1 for p in projects if t in p["tags"])
            m = re.search(r"\((\d+)\)", txt)
            if not m or int(m.group(1)) != expected_n:
                tag_counts_ok = False
            checked_tags += 1
        check("Q03", tag_counts_ok and checked_tags == 8, f"verified {checked_tags} tag frequency buttons")

        # F04 drawer + audio + F05 Esc/focus
        page.locator('.card-detail-btn[data-open="p01"]').focus()
        page.click('.card-detail-btn[data-open="p01"]')
        page.wait_for_selector("#project-drawer:not([hidden])")
        dtitle = page.locator("#drawer-title").inner_text()
        rows = page.locator("#drawer-specs-table tr").count()
        mats_ok = "黄铜" in page.locator("#drawer-facts").inner_text()
        page.click("#drawer-play")
        audio_on = page.locator("#drawer-play").get_attribute("aria-pressed") == "true"
        page.click("#drawer-play")
        audio_off = page.locator("#drawer-play").get_attribute("aria-pressed") == "false"
        if capture:
            page.screenshot(path=str(EVIDENCE / "02_detail_drawer_desktop.png"), full_page=False)
        page.keyboard.press("Escape")
        drawer_hidden = page.locator("#project-drawer").is_hidden()
        focused_open = page.evaluate("document.activeElement && document.activeElement.getAttribute('data-open')")
        check("F04", dtitle == "潮汐回声室" and rows == 4 and mats_ok and audio_on and audio_off, f"title={dtitle}, rows={rows}, audio={audio_on}/{audio_off}")
        # backdrop close
        page.click('.card-detail-btn[data-open="p02"]')
        page.click("#drawer-backdrop", position={"x": 20, "y": 300})
        backdrop_closed = page.locator("#project-drawer").is_hidden()
        check("F05", drawer_hidden and focused_open == "p01" and backdrop_closed, f"esc={drawer_hidden}, restored_focus={focused_open}, backdrop={backdrop_closed}")

        # F06 shortlist + localStorage persistence
        page.click('.fav-btn[data-fav="p01"]')
        page.click('.fav-btn[data-fav="p04"]')
        cnt_before = page.locator("#shortlist-count").inner_text()
        ls_raw = page.evaluate("localStorage.getItem('syb_shortlist_v1')")
        page.reload(timeout=15000)
        page.wait_for_selector(".project-card")
        cnt_after = page.locator("#shortlist-count").inner_text()
        page.click("#shortlist-btn")
        items_len = page.locator("#shortlist-items li button").count()
        page.click("#shortlist-clear")
        cnt_cleared = page.locator("#shortlist-count").inner_text()
        page.click("#shortlist-close")
        check("F06", cnt_before == "2" and cnt_after == "2" and items_len == 2 and cnt_cleared == "0" and '"p01"' in (ls_raw or ""), f"persisted={cnt_after}, cleared={cnt_cleared}")

        # V05 theme persistence
        page.click("#theme-toggle")
        theme1 = page.get_attribute("html", "data-theme")
        ls_theme = page.evaluate("localStorage.getItem('syb_theme_v1')")
        page.reload(timeout=15000)
        page.wait_for_selector(".project-card")
        theme2 = page.get_attribute("html", "data-theme")
        if capture:
            page.screenshot(path=str(EVIDENCE / "03_light_theme_desktop.png"), full_page=False)
        page.click("#theme-toggle")
        check("V05", theme1 == "light" and ls_theme == "light" and theme2 == "light", f"theme1={theme1}, persisted={theme2}")

        # F07 form validation
        page.fill("#cf-name", "A")
        page.fill("#cf-email", "bad-email")
        page.fill("#cf-message", "太短")
        page.click('#contact-form button[type="submit"]')
        err_name = page.locator("#err-name").inner_text()
        err_email = page.locator("#err-email").inner_text()
        err_msg = page.locator("#err-message").inner_text()
        invalid_state = page.locator("#form-status").get_attribute("data-state") == "error"
        page.fill("#cf-name", "林策展")
        page.fill("#cf-email", "lin@example.org")
        page.fill("#cf-message", "计划在美术馆西展厅举办为期三个月的声音装置个展。")
        page.click('#contact-form button[type="submit"]')
        st = page.locator("#form-status").inner_text()
        check("F07", len(err_name) > 2 and len(err_email) > 2 and len(err_msg) > 2 and invalid_state and "SYB-" in st and page.locator("#form-status").get_attribute("data-state") == "success", f"validation_errors_ok, success_code_in_msg={'SYB-' in st}")

        # V04 mobile 390x844
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="zh-CN")
        mp = mctx.new_page()
        mp.on("pageerror", lambda e: errors.append(str(e)))
        mp.goto(base_url + "/index.html", timeout=15000)
        mp.wait_for_selector(".project-card")
        mov = mp.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        col_tops = mp.locator(".project-card").evaluate_all("els => els.slice(0,2).map(e => e.getBoundingClientRect().top)")
        stacked = len(col_tops) == 2 and col_tops[1] > col_tops[0]
        menu_btn_visible = mp.locator("#menu-toggle").is_visible()
        nav_hidden_init = not mp.locator("#main-nav").is_visible()
        mp.click("#menu-toggle")
        nav_open = mp.locator("#main-nav").is_visible() and mp.get_attribute("#menu-toggle", "aria-expanded") == "true"
        mp.click("#menu-toggle")
        nav_closed = not mp.locator("#main-nav").is_visible()
        if capture:
            mp.screenshot(path=str(EVIDENCE / "04_mobile_390_portfolio.png"), full_page=False)
        check("V04", (not mov) and stacked and menu_btn_visible and nav_hidden_init and nav_open and nav_closed, f"mobile_overflow={mov}, stacked={stacked}, menu_toggle={nav_open and nav_closed}")
        mctx.close()

        check("F08", len(ext_urls) == 0 and len(errors) == 0, f"external_refs={len(ext_urls)}, runtime_errors={len(errors)} ({errors[:1]})")
        ctx.close()
    finally:
        if browser:
            browser.close()
        pw.stop()
        server.shutdown()
        server.server_close()

    items_out = []
    total_score = 0
    max_score = 0
    for r in rubric:
        passed = bool(res[r["id"]])
        pts = r["points"] if passed else 0
        total_score += pts
        max_score += r["points"]
        items_out.append({**r, "pass": passed, "earned": pts})
    report = {
        "pid": 8379,
        "all_pass": total_score == max_score,
        "score": total_score,
        "max_score": max_score,
        "passed_count": sum(1 for r in items_out if r["pass"]),
        "total_items": len(items_out),
        "duration_seconds": round(time.time() - t0, 2),
        "items": items_out,
        "notes": notes,
    }
    (EVIDENCE / "rubric_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        f"ClawHunt #8379 Rubric Result: score={total_score}/{max_score}, passed={report['passed_count']}/{len(items_out)}, duration={report['duration_seconds']}s",
        *notes,
        "ALL PASS" if report["all_pass"] else "SOME CHECKS FAILED",
    ]
    text = "\n".join(lines)
    print(text)
    if log_path:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        Path(log_path).write_text(text + "\n", encoding="utf-8")
    return 0 if report["all_pass"] else 1


def n_cards_shown(page):
    return page.locator(".project-card").count()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", action="store_true", help="save Playwright screenshots into evidence/")
    ap.add_argument("--log", default=None, help="write plain-text summary log to path")
    args = ap.parse_args()
    sys.exit(run(log_path=args.log, capture=args.capture))
