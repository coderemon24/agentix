/**
 * Playwright Functional E2E Smoke Check (agx qa)
 * Verifies HTTP status, console errors, uncaught page errors, 5xx responses,
 * horizontal overflow, and dead-link hygiene across desktop & mobile viewports.
 *
 * Usage:
 *   node tests/qa/e2e-smoke.js --url=http://127.0.0.1:8000/dashboard --output=.agentix/qa/smoke
 *   node tests/qa/e2e-smoke.js --file=tests/visual-qa/fixtures/sample-page.html
 */

import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
import { pathToFileURL } from 'url';

const VIEWPORTS = [
    { name: 'desktop-1440', width: 1440, height: 900, isMobile: false, hasTouch: false },
    { name: 'mobile-375', width: 375, height: 667, isMobile: true, hasTouch: true },
];

function parseArgs() {
    const args = process.argv.slice(2);
    const parsed = {
        url: '',
        file: '',
        output: '',
        strict: false,
    };

    for (const arg of args) {
        if (arg.startsWith('--url=')) {
            parsed.url = arg.substring(6);
        } else if (arg.startsWith('--file=')) {
            parsed.file = arg.substring(7);
        } else if (arg.startsWith('--output=')) {
            parsed.output = path.resolve(process.cwd(), arg.substring(9));
        } else if (arg === '--strict') {
            parsed.strict = true;
        }
    }
    return parsed;
}

async function runSmoke() {
    const config = parseArgs();
    const targetUrl = config.url || (config.file ? pathToFileURL(path.resolve(config.file)).href : '');

    if (!targetUrl) {
        console.error('[SQA] Error: Please specify --url=<URL> or --file=<FilePath>');
        process.exit(1);
    }

    console.log(`[SQA] Running functional E2E smoke check: ${targetUrl}`);

    const browser = await chromium.launch({ headless: true });
    const report = {
        target: targetUrl,
        timestamp: new Date().toISOString(),
        viewports: [],
        passed: true,
    };

    try {
        for (const vp of VIEWPORTS) {
            const context = await browser.newContext({
                viewport: { width: vp.width, height: vp.height },
                isMobile: vp.isMobile,
                hasTouch: vp.hasTouch,
            });
            const page = await context.newPage();

            const consoleErrors = [];
            const pageErrors = [];
            const serverErrors = [];

            page.on('console', (msg) => {
                if (msg.type() === 'error') {
                    consoleErrors.push(msg.text());
                }
            });
            page.on('pageerror', (err) => {
                pageErrors.push(err.message);
            });
            page.on('response', (res) => {
                if (res.status() >= 500) {
                    serverErrors.push({ url: res.url(), status: res.status() });
                }
            });

            const response = await page.goto(targetUrl, { waitUntil: 'networkidle', timeout: 30000 });
            const status = response ? response.status() : 200;

            const domAudit = await page.evaluate(() => {
                const overflow = document.documentElement.scrollWidth > window.innerWidth;
                const deadLinks = Array.from(document.querySelectorAll('a[href]'))
                    .map((a) => a.getAttribute('href') || '')
                    .filter((href) => href.trim() === '#' || href.trim().toLowerCase().startsWith('javascript:void'))
                    .length;
                const title = document.title || '';
                return { overflow, deadLinks, title };
            });

            const vpPassed =
                status < 400 &&
                consoleErrors.length === 0 &&
                pageErrors.length === 0 &&
                serverErrors.length === 0 &&
                !domAudit.overflow &&
                (!config.strict || domAudit.deadLinks === 0);

            if (!vpPassed) {
                report.passed = false;
            }

            report.viewports.push({
                viewport: vp.name,
                status,
                title: domAudit.title,
                consoleErrors,
                pageErrors,
                serverErrors,
                horizontalOverflow: domAudit.overflow,
                deadLinks: domAudit.deadLinks,
                passed: vpPassed,
            });

            const tag = vpPassed ? 'PASS' : 'FAIL';
            console.log(
                `[SQA] [${tag}] ${vp.name}: status=${status}, consoleErrors=${consoleErrors.length}, ` +
                `pageErrors=${pageErrors.length}, 5xx=${serverErrors.length}, overflow=${domAudit.overflow}, deadLinks=${domAudit.deadLinks}`
            );

            await context.close();
        }
    } finally {
        await browser.close();
    }

    if (config.output) {
        fs.mkdirSync(config.output, { recursive: true });
        const outFile = path.join(config.output, 'smoke-report.json');
        fs.writeFileSync(outFile, JSON.stringify(report, null, 2), 'utf-8');
        console.log(`[SQA] Smoke report saved: ${outFile}`);
    }

    if (!report.passed) {
        console.error('[SQA] Functional smoke check FAILED.');
        process.exit(1);
    }

    console.log('[SQA] Functional smoke check PASSED.');
}

runSmoke().catch((err) => {
    console.error('[SQA] Fatal smoke error:', err);
    process.exit(1);
});
