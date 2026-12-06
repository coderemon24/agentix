#!/usr/bin/env node

/**
 * Agentix (agx) CLI Node.js Runner
 * Resolves the target project root and spawns the bundled agx.py engine.
 */

import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const packageRoot = path.resolve(__dirname, '..');
const scriptPath = path.resolve(packageRoot, 'scripts/agx.py');
const args = process.argv.slice(2);
const rawCmd = (args[0] || '').toLowerCase();

function findProjectRoot(startDir) {
    // When initializing a workspace, always target the current directory
    if (rawCmd === 'init') {
        return startDir;
    }

    let current = path.resolve(startDir);
    while (true) {
        if (
            fs.existsSync(path.join(current, '.agentix')) ||
            fs.existsSync(path.join(current, '.orchestrator.json')) ||
            fs.existsSync(path.join(current, '.git'))
        ) {
            return current;
        }
        const parent = path.dirname(current);
        if (parent === current) {
            return startDir;
        }
        current = parent;
    }
}

const projectRoot = findProjectRoot(process.cwd());
const isWindows = process.platform === 'win32';
const candidates = isWindows ? ['python', 'py'] : ['python3', 'python'];

function runWithCandidate(index) {
    if (index >= candidates.length) {
        console.error('[AGENTIX] Error: Python 3.10+ not found in PATH. Please install Python 3.');
        process.exit(1);
    }

    const pythonCmd = candidates[index];
    const extraArgs = pythonCmd === 'py' ? ['-3'] : [];

    const child = spawn(pythonCmd, [...extraArgs, scriptPath, ...args], {
        stdio: 'inherit',
        cwd: projectRoot,
        env: {
            ...process.env,
            AGENTIX_PACKAGE_ROOT: packageRoot,
            AGENTIX_PROJECT_ROOT: projectRoot,
        },
    });

    child.on('error', (err) => {
        if (err.code === 'ENOENT') {
            runWithCandidate(index + 1);
        } else {
            console.error('[AGENTIX] Execution error:', err.message);
            process.exit(1);
        }
    });

    child.on('close', (code) => {
        process.exit(code ?? 0);
    });
}

runWithCandidate(0);
