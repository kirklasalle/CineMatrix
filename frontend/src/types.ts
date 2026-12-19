export type ProviderType = 'openai' | 'local' | 'anthropic' | 'google' | 'openrouter' | 'groq';

export interface ProviderConfig {
    id?: string;
    name?: string;
    type: ProviderType;
    api_key?: string;
    base_url?: string;
    model_name?: string;
    storyboard_style?: string;
    allow_cloud_image_fallback?: boolean;
    has_api_key?: boolean;
}

export interface ProviderModel {
    id: string;
    name?: string;
}

export interface ProviderBalance {
    status: 'success' | 'error' | 'unsupported' | string;
    credits?: number;
    usage?: number;
    balance?: number;
    message?: string;
}

export interface SavedProject {
    id: string;
    name: string;
    description: string;
    created_at: string;
    scene_count: number;
    frame_count: number;
    rendered_frame_count?: number;
    character_count: number;
    script_filename?: string | null;
    script_format?: string | null;
}

export interface StoryboardFrame {
    id: string;
    scene_number: number;
    heading: string;
    description: string;
    image_path?: string | null;
    shot_type?: string;
    intensity_score?: number;
    intensity_type?: string;
    moment_summary?: string;
    lens?: string;
    camera_movement?: string;
    lighting?: string;
    imageError?: string | null;
    generating?: boolean;
    motion_preset?: string;
    video_path?: string | null;
    video_status?: string;
}

const PROVIDER_TYPES: ProviderType[] = ['openai', 'local', 'anthropic', 'google', 'openrouter', 'groq'];

export function isProviderType(value: unknown): value is ProviderType {
    return typeof value === 'string' && PROVIDER_TYPES.includes(value as ProviderType);
}

export function parseProviderConfig(value: unknown): ProviderConfig | null {
    if (typeof value !== 'object' || value === null || !('type' in value) || !isProviderType(value.type)) {
        return null;
    }

    const config: ProviderConfig = { type: value.type };
    if ('id' in value && typeof value.id === 'string') config.id = value.id;
    if ('name' in value && typeof value.name === 'string') config.name = value.name;
    if ('api_key' in value && typeof value.api_key === 'string') config.api_key = value.api_key;
    if ('base_url' in value && typeof value.base_url === 'string') config.base_url = value.base_url;
    if ('model_name' in value && typeof value.model_name === 'string') config.model_name = value.model_name;
    if ('storyboard_style' in value && typeof value.storyboard_style === 'string') config.storyboard_style = value.storyboard_style;
    if ('allow_cloud_image_fallback' in value && typeof value.allow_cloud_image_fallback === 'boolean') {
        config.allow_cloud_image_fallback = value.allow_cloud_image_fallback;
    }
    if ('has_api_key' in value && typeof value.has_api_key === 'boolean') config.has_api_key = value.has_api_key;
    return config;
}

export function parseProviderModels(value: unknown): ProviderModel[] {
    if (!Array.isArray(value)) return [];
    return value.filter((model): model is ProviderModel => (
        typeof model === 'object'
        && model !== null
        && 'id' in model
        && typeof model.id === 'string'
        && (!('name' in model) || typeof model.name === 'string')
    ));
}
