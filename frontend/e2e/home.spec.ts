import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

async function mockBackend(
    page: import('@playwright/test').Page,
    failProjectList = false,
    projectList: object[] = [],
) {
    let remainingProjectFailures = failProjectList ? 1 : 0;
    await page.route('http://127.0.0.1:8000/**', async (route) => {
        const request = route.request();
        const url = new URL(request.url());

        if (url.pathname === '/system/session-token') {
            await route.fulfill({ json: { token: 'browser-test-token' } });
        } else if (url.pathname === '/providers/config') {
            await route.fulfill({
                json: {
                    type: 'local',
                    has_api_key: false,
                    base_url: 'http://localhost:11434',
                    model_name: '',
                    storyboard_style: 'oscar_prestige',
                },
            });
        } else if (url.pathname === '/examples' && request.method() === 'GET') {
            await route.fulfill({ json: [] });
        } else if (url.pathname === '/characters/library' && request.method() === 'GET') {
            await route.fulfill({ json: [] });
        } else if (url.pathname === '/characters/library/stats' && request.method() === 'GET') {
            await route.fulfill({ json: {} });
        } else if (url.pathname === '/graphic-novel/layouts' && request.method() === 'GET') {
            await route.fulfill({ json: { layouts: [] } });
        } else if (url.pathname === '/knowledge/stats') {
            await route.fulfill({ json: {} });
        } else if (url.pathname === '/projects' && request.method() === 'GET') {
            const shouldFail = remainingProjectFailures > 0;
            remainingProjectFailures = Math.max(0, remainingProjectFailures - 1);
            await route.fulfill({
                status: shouldFail ? 503 : 200,
                json: shouldFail ? { detail: 'Temporarily unavailable' } : projectList,
            });
        } else {
            await route.fulfill({ json: {} });
        }
    });
}

test.beforeEach(async ({ page }) => {
    await mockBackend(page);
});

test('opens the project dashboard with its main navigation', async ({ page }) => {
    await page.goto('/');

    await expect(page.getByRole('heading', { name: 'Directed by Intelligence.' })).toBeVisible();
    await expect(page.getByRole('main')).toBeVisible();
    await expect(page.getByRole('navigation')).toContainText('Projects');
});

test('reports and recovers from a project-list request failure', async ({ page }) => {
    await mockBackend(page, true);
    await page.goto('/');

    await expect(page.getByRole('alert')).toContainText('Unable to load projects');
    await page.getByRole('button', { name: 'Retry project list' }).click();
    await expect(page.getByRole('alert')).toHaveCount(0);
    await expect(page.getByRole('heading', { name: 'No Storyboard Projects Yet' })).toBeVisible();
});

test('exposes accessible project actions and passes the project-card axe audit', async ({ page }) => {
    const project = {
        id: 'project-accessibility-test',
        name: 'Accessible Project',
        description: 'Project card action and metric check.',
        created_at: '2026-12-19T00:00:00Z',
        scene_count: 3,
        frame_count: 2,
        rendered_frame_count: 1,
        character_count: 1,
        script_filename: 'sample.fountain',
        script_format: 'fountain',
    };
    await mockBackend(page, false, [project]);
    await page.goto('/');

    await expect(page.getByRole('button', { name: project.name, exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: `Delete ${project.name}` })).toBeVisible();
    await expect(page.getByRole('button', { name: `Download storyboard PDF for ${project.name}` })).toBeVisible();
    await expect(page.getByLabel(`${project.name} metrics`).getByText('2', { exact: true })).toBeVisible();

    const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();
    expect(results.violations.filter(
        (violation) => violation.impact === 'serious' || violation.impact === 'critical',
    )).toEqual([]);
});

test('no-project studio and examples views pass serious/critical axe checks', async ({ page }) => {
    await mockBackend(page);
    await page.goto('/');

    for (const view of ['Cast', 'Table Read', 'Story Doctor', 'Graphic Novel', 'Examples (27)']) {
        await page.getByRole('button', { name: view, exact: true }).click();
        if (view === 'Examples (27)') {
            await expect(page.getByText('Loading sample scripts catalog...')).toHaveCount(0);
        } else if (view === 'Cast') {
            await expect(page.getByText('Create and analyze a project to see its character profiles.')).toBeVisible();
        } else {
            await expect(page.getByRole('heading', { name: 'No Project Selected' })).toBeVisible();
        }

        const results = await new AxeBuilder({ page })
            .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
            .analyze();
        expect(results.violations.filter(
            (violation) => violation.impact === 'serious' || violation.impact === 'critical',
        ), `${view} view`).toEqual([]);
    }
});

test('has no serious or critical WCAG A/AA violations on the dashboard', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Directed by Intelligence.' })).toBeVisible();

    const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();
    const seriousViolations = results.violations.filter(
        (violation) => violation.impact === 'serious' || violation.impact === 'critical',
    );

    expect(seriousViolations).toEqual([]);
});
