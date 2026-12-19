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
        } else if (url.pathname === '/providers/image-status' && request.method() === 'GET') {
            await route.fulfill({
                json: {
                    ready: true,
                    provider: 'Test Image Provider',
                    tier: 'free',
                    message: 'Ready',
                    models_available: [{ name: 'Test Model', status: 'ready', tier: 'free' }],
                },
            });
        } else if (url.pathname === '/projects/accessibility-project/production-status') {
            await route.fulfill({
                json: {
                    project_id: 'accessibility-project',
                    project_name: 'Accessibility Project',
                    scene_count: 1,
                    frame_count: 0,
                    rendered_frame_count: 0,
                    character_count: 0,
                    has_animatic_reel: false,
                    pacing_grade: 'N/A',
                    act_distribution: { act_1: 0, act_2a: 0, act_2b: 0, act_3: 0 },
                    stages: {
                        script_ingested: true,
                        story_doctor_ready: false,
                        cast_ready: false,
                        storyboard_ready: false,
                        frames_rendered: false,
                        pitch_ready: false,
                    },
                },
            });
        } else if (url.pathname === '/projects/accessibility-project' && request.method() === 'GET') {
            await route.fulfill({
                json: {
                    frames: [{
                        id: 'accessibility-frame',
                        scene_number: 1,
                        heading: 'INT. TEST ROOM - DAY',
                        description: 'A cleanly staged accessibility test frame.',
                        image_path: null,
                        shot_type: 'Wide Shot',
                        intensity_score: 4,
                        intensity_type: 'steady',
                        moment_summary: 'The scene begins.',
                        lens: '35mm',
                        camera_movement: 'Static',
                        lighting: 'Soft daylight',
                    }],
                },
            });
        } else if (url.pathname === '/projects/accessibility-project/characters') {
            await route.fulfill({ json: [] });
        } else if (url.pathname === '/projects/accessibility-project/analysis/beat-sheet') {
            await route.fulfill({ json: { beats: [] } });
        } else if (url.pathname === '/projects/accessibility-project/analysis/narrative-arc') {
            await route.fulfill({ json: { arc: [] } });
        } else if (url.pathname === '/projects/accessibility-project/analysis/coverage') {
            await route.fulfill({
                json: {
                    pacing_grade: 'N/A',
                    estimated_page_count: 0,
                    scene_count: 0,
                    cast_size: 0,
                    average_intensity: 0,
                    act_distribution: { act_1: 0, act_2a: 0, act_2b: 0, act_3: 0 },
                    strengths: [],
                    recommendations: [],
                },
            });
        } else if (url.pathname === '/projects/accessibility-project/scenes') {
            await route.fulfill({ json: [] });
        } else if (url.pathname === '/projects/accessibility-project/readthrough/scene/1') {
            await route.fulfill({
                json: {
                    project_id: 'accessibility-project',
                    scene_number: 1,
                    heading: 'INT. TEST ROOM - DAY',
                    cues: [],
                    total_duration: 0,
                },
            });
        } else if (url.pathname === '/projects/accessibility-project/graphic-novel/pages') {
            await route.fulfill({ json: { pages: [] } });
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
    expect(results.violations).toEqual([]);
});

test('no-project studio and examples views pass WCAG A/AA axe checks', async ({ page }) => {
    await mockBackend(page);
    await page.goto('/');

    for (const view of ['Cast', 'Table Read', 'Story Doctor', 'Graphic Novel', 'Examples (27)', 'Config']) {
        await page.getByRole('button', { name: view, exact: true }).click();
        if (view === 'Examples (27)') {
            await expect(page.getByText('Loading sample scripts catalog...')).toHaveCount(0);
        } else if (view === 'Cast') {
            await expect(page.getByText('Create and analyze a project to see its character profiles.')).toBeVisible();
        } else if (view === 'Config') {
            await expect(page.getByRole('heading', { name: 'AI Provider Management' })).toBeVisible();
        } else {
            await expect(page.getByRole('heading', { name: 'No Project Selected' })).toBeVisible();
        }

        const results = await new AxeBuilder({ page })
            .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
            .analyze();
        expect(results.violations.map(({ id, impact, nodes }) => ({
            id,
            impact,
            count: nodes.length,
            samples: nodes.slice(0, 5).map(({ html, any }) => ({
                html: html.slice(0, 160),
                details: any[0]?.data,
            })),
        })), `${view} view`).toEqual([]);
    }
});

test('project-backed production views pass WCAG A/AA axe checks', async ({ page }) => {
    const project = {
        id: 'accessibility-project',
        name: 'Accessibility Project',
        description: 'Project-backed studio accessibility check.',
        created_at: '2026-12-19T00:00:00Z',
        scene_count: 1,
        frame_count: 0,
        rendered_frame_count: 0,
        character_count: 0,
        script_filename: 'sample.fountain',
        script_format: 'fountain',
    };
    await mockBackend(page, false, [project]);
    await page.goto('/');
    await page.getByRole('button', { name: project.name, exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Storyboard Discovery' })).toBeVisible();
    await expect(page.getByText('INT. TEST ROOM - DAY')).toBeVisible();

    for (const view of ['upload', 'gallery', 'characters', 'story_doctor', 'table_read', 'graphic_novel']) {
        const stageLabels: Record<string, string> = {
            upload: '1. Script & Acts Ingest',
            gallery: '4. Storyboard & Reel Shots & 24 FPS',
            characters: '3. Cast & Look-Book Voices & Visuals',
            story_doctor: '2. Story Doctor Acts I–III',
            table_read: '5. Table Read & Sound Audio & Score',
            graphic_novel: '6. Graphic Novel & Pitch Print & Delivery',
        };
        await page.getByRole('button', { name: stageLabels[view], exact: true }).click();

        if (view === 'gallery') {
            const showModelChain = page.getByRole('button', { name: 'Show Model Chain' });
            await expect(showModelChain).toBeVisible();
            await showModelChain.click();
            await expect(page.getByRole('button', { name: 'Hide Model Chain' })).toHaveAttribute('aria-expanded', 'true');
        }

        const results = await new AxeBuilder({ page })
            .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
            .analyze();
        expect(results.violations.map(({ id, impact, nodes }) => ({
            id,
            impact,
            count: nodes.length,
            samples: nodes.slice(0, 5).map(({ html, any }) => ({
                html: html.slice(0, 160),
                details: any[0]?.data,
            })),
        })), `${view} project view`).toEqual([]);
    }
});

test('dashboard has no WCAG A/AA axe violations', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Directed by Intelligence.' })).toBeVisible();

    const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();
    expect(results.violations).toEqual([]);
});
