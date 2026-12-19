import { afterEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { ExampleScriptMeta, ExampleScriptsHub } from '../components/ExampleScriptsHub';

const examples: ExampleScriptMeta[] = [
    {
        id: 'format-example',
        category: 'formats',
        filename: 'sample_parser.fdx',
        title: 'Script Example Zulu',
        format: 'fdx',
        genre: 'Mystery',
        style: 'film_noir',
        target_engine: 'Final Draft Parser',
        duration: '2 min',
        scene_count: 2,
        description: 'A parser example.',
        tags: ['parser'],
    },
    {
        id: 'project-template',
        category: 'genres',
        filename: 'sample_template.fountain',
        title: 'Project Template Alpha',
        format: 'fountain',
        genre: 'Science Fiction',
        style: 'neo_noir_neon',
        target_engine: 'Storyboard Engine',
        duration: '5 min',
        scene_count: 8,
        description: 'A reusable project template.',
        tags: ['template'],
    },
];

describe('Example catalog filters', () => {
    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it('separates project templates from script examples', async () => {
        vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
            const url = String(input);
            return Promise.resolve({
                ok: true,
                status: 200,
                json: async () => url.endsWith('/examples') ? examples : { content: '' },
            });
        }));

        render(<ExampleScriptsHub />);

        const catalog = await screen.findByRole('heading', { name: 'Script Example Zulu' });
        expect(catalog).toBeTruthy();
        expect(screen.getByRole('heading', { name: 'Project Template Alpha' })).toBeTruthy();

        fireEvent.change(screen.getByLabelText('Example type'), { target: { value: 'templates' } });

        expect(screen.getByRole('heading', { name: 'Project Template Alpha' })).toBeTruthy();
        expect(screen.queryByRole('heading', { name: 'Script Example Zulu' })).toBeNull();
    });

    it('searches metadata and sorts matching examples', async () => {
        vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
            const url = String(input);
            return Promise.resolve({
                ok: true,
                status: 200,
                json: async () => url.endsWith('/examples') ? examples : { content: '' },
            });
        }));

        render(<ExampleScriptsHub />);

        await screen.findByRole('heading', { name: 'Script Example Zulu' });
        fireEvent.change(screen.getByLabelText('Sort examples'), { target: { value: 'title-asc' } });

        expect(screen.getAllByRole('heading', { level: 3 }).map((heading) => heading.textContent)).toEqual([
            'Project Template Alpha',
            'Script Example Zulu',
        ]);

        fireEvent.change(screen.getByLabelText('Search examples'), { target: { value: 'storyboard engine' } });
        const result = screen.getByRole('heading', { name: 'Project Template Alpha' });
        expect(result).toBeTruthy();
        expect(screen.queryByRole('heading', { name: 'Script Example Zulu' })).toBeNull();
        expect(screen.getByText('Project Template', { exact: true })).toBeTruthy();
    });
});
