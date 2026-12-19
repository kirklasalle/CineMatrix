import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { resolveAssetUrl, API_BASE } from '../utils/api';
import { ProductionPipelineRail } from '../components/ProductionPipelineRail';
import { StoryDoctorView } from '../components/StoryDoctorView';

describe('API & Asset Resolution (CRIT-02)', () => {
    it('resolves relative static paths against API_BASE', () => {
        expect(resolveAssetUrl('/static/images/frame_1.png')).toBe(`${API_BASE}/static/images/frame_1.png`);
        expect(resolveAssetUrl('static/videos/reel.mp4')).toBe(`${API_BASE}/static/videos/reel.mp4`);
    });

    it('preserves data URIs and absolute http(s) URLs', () => {
        expect(resolveAssetUrl('data:image/png;base64,AAAA')).toBe('data:image/png;base64,AAAA');
        expect(resolveAssetUrl('https://cdn.example.com/a.png')).toBe('https://cdn.example.com/a.png');
        expect(resolveAssetUrl('')).toBe('');
    });
});

describe('All-Acts Production Pipeline Rail (PROD-01)', () => {
    beforeEach(() => {
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
            ok: true,
            json: async () => ({
                project_id: 'proj-1',
                project_name: 'The Alchemist Horizon',
                scene_count: 15,
                frame_count: 15,
                rendered_frame_count: 15,
                character_count: 4,
                has_animatic_reel: true,
                pacing_grade: 'A (Oscar Grade)',
                act_distribution: { act_1: 4, act_2a: 4, act_2b: 4, act_3: 3 },
                stages: {
                    script_ingested: true,
                    story_doctor_ready: true,
                    cast_ready: true,
                    storyboard_ready: true,
                    frames_rendered: true,
                    pitch_ready: true,
                },
            }),
        }));
    });

    it('renders all 6 guided stages and Greenlight Package button', async () => {
        const onNavigate = vi.fn();
        render(
            <ProductionPipelineRail
                projectId="proj-1"
                currentView="story_doctor"
                onNavigate={onNavigate}
            />
        );

        await waitFor(() => {
            expect(screen.getByText(/The Alchemist Horizon/i)).toBeTruthy();
        });
        expect(screen.getByText(/1\. Script & Acts/i)).toBeTruthy();
        expect(screen.getByText(/2\. Story Doctor/i)).toBeTruthy();
        expect(screen.getByText(/6\. Graphic Novel & Pitch/i)).toBeTruthy();
        expect(screen.getByText(/Greenlight Package/i)).toBeTruthy();
    });
});

describe('StoryDoctorView Executive Coverage & Act Tabs (PROD-02)', () => {
    beforeEach(() => {
        vi.stubGlobal('fetch', vi.fn().mockImplementation((url: string) => {
            if (url.includes('beat-sheet')) {
                return Promise.resolve({
                    ok: true,
                    json: async () => ({
                        beats: [{
                            id: 'midpoint',
                            name: 'Midpoint',
                            act: 'Act IIA -> IIB',
                            act_key: 'act_2a',
                            target_pct: 50,
                            description: 'Stakes raise from public to personal.',
                            matched_scene_number: 8,
                            scene_heading: 'INT. VAULT - NIGHT',
                            scene_excerpt: 'Elena opens the vault.',
                            intensity_score: 8.5,
                            intensity_type: 'Climax',
                            moment_summary: 'The truth is revealed.',
                        }],
                    }),
                });
            }
            if (url.includes('narrative-arc')) {
                return Promise.resolve({ ok: true, json: async () => ({ arc: [] }) });
            }
            return Promise.resolve({
                ok: true,
                json: async () => ({
                    title: 'Test Feature',
                    scene_count: 15,
                    estimated_page_count: 24,
                    lead_characters: ['ELENA'],
                    cast_size: 4,
                    average_intensity: 7.4,
                    pacing_grade: 'A (Oscar Grade)',
                    act_distribution: { act_1: 4, act_2a: 4, act_2b: 4, act_3: 3 },
                    strengths: ['Strong Act III crescendo'],
                    recommendations: ['Sharpen Act I catalyst'],
                }),
            });
        }));
    });

    it('renders measured strengths, dramaturgy notes, and Act I-III filter tabs', async () => {
        render(<StoryDoctorView projectId="proj-1" />);
        await waitFor(() => {
            expect(screen.getByText('Strong Act III crescendo')).toBeTruthy();
        });
        expect(screen.getByText('Sharpen Act I catalyst')).toBeTruthy();
        expect(screen.getByText('Act I · Setup')).toBeTruthy();
        expect(screen.getByText('Act III · Finale')).toBeTruthy();
    });
});
