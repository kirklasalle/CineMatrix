import { afterEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import App from '../App';

describe('Projects home', () => {
    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it('opens on user projects and reveals templates only when requested', async () => {
        vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
            const url = String(input);
            const data = url.endsWith('/projects') || url.endsWith('/examples') ? [] : null;
            return Promise.resolve({
                ok: true,
                status: 200,
                json: async () => data,
            });
        }));

        render(<App />);

        expect(await screen.findByRole('heading', { name: 'User Projects' })).toBeTruthy();
        expect(screen.queryByRole('heading', { name: 'Examples & Project Templates' })).toBeNull();
        expect(screen.getByRole('button', { name: 'Examples' })).toBeTruthy();

        fireEvent.click(screen.getByRole('button', { name: 'Browse Templates' }));
        expect(await screen.findByRole('heading', { name: 'Examples & Project Templates' })).toBeTruthy();
    });
});
