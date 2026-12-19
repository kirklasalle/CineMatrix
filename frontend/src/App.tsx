import { useState, useEffect, useCallback } from 'react'
import { Clapperboard, Settings, Plus, Bug, Users, Film, Sparkles, Layers, BookOpen, Mic, Power, CheckCircle, Keyboard } from 'lucide-react'
import { ScriptUploader } from './components/ScriptUploader'
import { Configuration } from './components/Configuration'
import { StoryboardGallery } from './components/StoryboardGallery'
import { CharacterLibraryView } from './components/CharacterLibraryView'
import { StoryDoctorView } from './components/StoryDoctorView'
import { TableReadStudio } from './components/TableReadStudio'
import { GraphicNovelStudio } from './components/GraphicNovelStudio'
import { ExampleScriptsHub, ExampleScriptMeta } from './components/ExampleScriptsHub'
import { ShutdownModal } from './components/ShutdownModal'
import { NleShortcutsModal } from './components/NleShortcutsModal'
import { ProductionPipelineRail, PipelineStageView } from './components/ProductionPipelineRail'
import { ApiErrorNotice } from './components/ApiErrorNotice'
import { ProjectCard } from './components/ProjectCard'
import { useNleKeyboardShortcuts, StudioView } from './hooks/useNleKeyboardShortcuts'
import { API_BASE, apiFetch, apiFetchJson, getErrorMessage } from './utils/api'
import { ProviderConfig, SavedProject } from './types'

function App() {
    const [view, setView] = useState<'home' | 'config' | 'upload' | 'gallery' | 'characters' | 'story_doctor' | 'table_read' | 'graphic_novel' | 'examples'>('home');
    const [projectId, setProjectId] = useState<string | null>(null);
    const [focusedSceneNumber, setFocusedSceneNumber] = useState<number | undefined>(undefined);
    const [config, setConfig] = useState<ProviderConfig | null>(null);
    const [projects, setProjects] = useState<SavedProject[]>([]);
    const [loadingProjects, setLoadingProjects] = useState(false);
    const [projectLoadError, setProjectLoadError] = useState<string | null>(null);
    const [globalErrors, setGlobalErrors] = useState<string[]>([]);

    // Shutdown State
    const [showShutdownModal, setShowShutdownModal] = useState(false);
    const [isShutDown, setIsShutDown] = useState(false);

    // NLE Shortcuts Modal State
    const [showNleShortcutsModal, setShowNleShortcutsModal] = useState(false);

    // Bind NLE Studio Switcher & Playback Hotkeys (1-9, J-K-L, ?, F, Space)
    useNleKeyboardShortcuts({
        currentView: view as StudioView,
        onNavigate: (targetView) => {
            if (targetView === 'upload' && !projectId) {
                handleCreateProject();
                return;
            }
            if (['gallery', 'characters', 'story_doctor', 'table_read', 'graphic_novel'].includes(targetView) && !projectId && projects.length > 0) {
                setProjectId(projects[0].id);
            }
            setView(targetView);
        },
        onToggleShortcutsModal: () => setShowNleShortcutsModal(prev => !prev),
    });

    // Fetch active provider config and project list
    useEffect(() => {
        loadConfig();
    }, []);

    // Refresh projects whenever navigating home
    useEffect(() => {
        if (view === 'home') {
            loadProjects();
        }
    }, [view]);

    const loadConfig = async () => {
        try {
            const data = await apiFetchJson<ProviderConfig | null>('/providers/config');
            if (data) setConfig(data);
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            console.error('Failed to load initial config', error);
            setGlobalErrors(prev => [...prev, `Configuration could not be loaded: ${message}`].slice(-20));
        }
    };

    const loadProjects = async () => {
        setLoadingProjects(true);
        setProjectLoadError(null);
        try {
            setProjects(await apiFetchJson<SavedProject[]>('/projects'));
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            console.error('Failed to load projects', error);
            setProjectLoadError(message);
        } finally {
            setLoadingProjects(false);
        }
    };

    const handleCreateProject = async () => {
        try {
            const data = await apiFetchJson<{ id: string }>('/projects', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: 'New Storyboard Project', description: 'AI Screenplay Analysis' })
            });
            setProjectId(data.id);
            setView('upload');
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            console.error('Failed to create project', error);
            setGlobalErrors(prev => [...prev, `Could not create project: ${message}`].slice(-20));
        }
    };

    const handleSelectProject = (id: string, targetView: 'gallery' | 'characters' | 'story_doctor' | 'table_read' | 'graphic_novel' = 'gallery') => {
        setProjectId(id);
        setView(targetView);
    };

    const handleDeleteProject = async (id: string, e: React.MouseEvent) => {
        e.stopPropagation();
        if (!window.confirm('Are you sure you want to delete this project and all its storyboard frames?')) {
            return;
        }
        try {
            const resp = await apiFetch(`/projects/${id}`, { method: 'DELETE' });
            if (resp.ok) {
                setProjects(prev => prev.filter(p => p.id !== id));
                if (projectId === id) {
                    setProjectId(null);
                }
            } else {
                throw new Error(`Project deletion failed (HTTP ${resp.status})`);
            }
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            console.error('Failed to delete project', error);
            setGlobalErrors(prev => [...prev, `Could not delete project: ${message}`].slice(-20));
        }
    };

    const handleExportDirectPdf = async (id: string, projectName: string, e: React.MouseEvent) => {
        e.stopPropagation();
        try {
            const resp = await apiFetch(`${API_BASE}/projects/${id}/export/storyboard.pdf`);
            if (!resp.ok) {
                alert('No storyboard frames generated yet for this project.');
                return;
            }
            const blob = await resp.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `storyboard-${projectName.toLowerCase().replace(/\s+/g, '-')}.pdf`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            console.error('Direct PDF export error', error);
            setGlobalErrors(prev => [...prev, `PDF export failed: ${message}`].slice(-20));
        }
    };

    const handleUploadSuccess = (_id: string) => {
        setView('gallery');
        loadProjects();
    };

    const handleExampleSelected = (example: ExampleScriptMeta, mode: 'launch' | 'load') => {
        if (mode === 'launch') {
            setProjectId(example.id);
        }
        setView('gallery');
        loadProjects();
    };

    const handleConfigSave = useCallback((newConfig: ProviderConfig | null) => {
        if (!newConfig) {
            setConfig(null);
            return;
        }
        // SECURITY (SEC-04): Never retain plaintext API keys in root App state.
        const { api_key: _redacted, ...safeConfig } = newConfig;
        setConfig({ ...safeConfig, api_key: '' });
    }, []);

    // Global Debug State
    useEffect(() => {
        const errorHandler = (e: ErrorEvent) => {
            setGlobalErrors(prev => [...prev, `${new Date().toLocaleTimeString()}: ${e.message}`].slice(-20));
        };
        window.addEventListener('error', errorHandler);
        return () => window.removeEventListener('error', errorHandler);
    }, []);

    const copyDebugInfo = async () => {
        const sanitizedConfig = config
            ? { ...config, api_key: config.has_api_key ? '[REDACTED]' : '' }
            : null;
        const info = {
            timestamp: new Date().toISOString(),
            userAgent: navigator.userAgent,
            currentView: view,
            projectId,
            config: sanitizedConfig,
            backendUrl: API_BASE,
            errors: globalErrors,
            localStorage: Object.keys(localStorage)
        };
        try {
            await navigator.clipboard.writeText(JSON.stringify(info, null, 2));
            setGlobalErrors(prev => [...prev, 'Debug info copied; API keys were redacted.'].slice(-20));
        } catch (error: unknown) {
            const message = getErrorMessage(error);
            setGlobalErrors(prev => [...prev, `Could not copy debug info: ${message}`].slice(-20));
        }
    };

    // If server is shut down, render safe exit screen
    if (isShutDown) {
        return (
            <div className="min-h-screen bg-slate-950 text-slate-50 flex items-center justify-center p-6 selection:bg-rose-500/30">
                <div className="glass-morphism rounded-3xl border border-rose-500/30 bg-slate-900/90 max-w-lg w-full p-8 text-center space-y-6 shadow-2xl shadow-rose-950/50 animate-in zoom-in-95 duration-300">
                    <div className="w-20 h-20 rounded-3xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center text-rose-400 mx-auto shadow-inner">
                        <Power className="w-10 h-10" />
                     </div>

                    <div className="space-y-2">
                        <h1 className="text-3xl font-black text-white">CineMatrix Shut Down</h1>
                        <p className="text-sm text-slate-400 leading-relaxed">
                            The server process and database connections have terminated cleanly.
                        </p>
                    </div>

                    <div className="p-4 rounded-2xl bg-slate-950/70 border border-white/5 text-left text-xs text-slate-400 space-y-2">
                        <div className="flex items-center gap-2 text-emerald-400 font-bold">
                            <CheckCircle className="w-4 h-4 shrink-0" />
                            <span>All your project data &amp; storyboards are safe</span>
                        </div>
                        <p className="text-slate-500 pl-6">
                            To start the application again, double-click <code className="text-indigo-300">start_cinematrix.bat</code> in the CineMatrix folder.
                        </p>
                    </div>

                    <p className="text-xs text-slate-500 font-medium">
                        You can now safely close this browser window.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-slate-950 text-slate-50 flex flex-col selection:bg-indigo-500/30">
            {/* Top Navigation */}
            <header className="border-b border-white/5 bg-slate-900/50 backdrop-blur-xl sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-4 min-h-16 py-2 flex flex-wrap items-center justify-between gap-2">
                    <button onClick={() => setView('home')} className="flex items-center gap-2.5 hover:opacity-80 transition-opacity shrink-0">
                        <div className="w-9 h-9 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center">
                            <Clapperboard className="w-5 h-5 text-indigo-400" />
                        </div>
                        <div className="text-left hidden sm:block">
                            <span className="text-lg font-black tracking-tight block leading-tight">CineMatrix</span>
                            <span className="text-[9px] uppercase tracking-widest text-indigo-400 font-bold block">Oscar Prestige</span>
                        </div>
                    </button>

                    <nav aria-label="Main navigation" className="order-3 basis-full md:order-2 md:basis-auto md:flex-1 min-w-0 flex flex-wrap items-center justify-center gap-1">
                        <button
                            aria-label="Projects"
                            onClick={() => setView('home')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'home' || view === 'gallery' || view === 'upload' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Layers className="w-4 h-4 text-indigo-400" />
                            <span className="hidden lg:inline">Projects</span>
                        </button>

                        <button
                            aria-label="Examples"
                            onClick={() => setView('examples')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'examples' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Sparkles className="w-4 h-4 text-amber-400" />
                            <span className="hidden lg:inline">Examples</span>
                        </button>

                        <button
                            aria-label="Cast"
                            onClick={() => setView('characters')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'characters' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Users className="w-4 h-4 text-violet-400" />
                            <span className="hidden lg:inline">Cast</span>
                        </button>

                        <button
                            aria-label="Table Read"
                            onClick={() => setView('table_read')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'table_read' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Mic className="w-4 h-4 text-cyan-400" />
                            <span className="hidden lg:inline">Table Read</span>
                        </button>

                        <button
                            aria-label="Story Doctor"
                            onClick={() => setView('story_doctor')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'story_doctor' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <BookOpen className="w-4 h-4 text-amber-400" />
                            <span className="hidden lg:inline">Story Doctor</span>
                        </button>

                        <button
                            aria-label="Graphic Novel"
                            onClick={() => setView('graphic_novel')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'graphic_novel' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Sparkles className="w-4 h-4 text-rose-400" />
                            <span className="hidden lg:inline">Graphic Novel</span>
                        </button>

                        <button
                            aria-label="Configuration"
                            onClick={() => setView('config')}
                            className={`text-xs md:text-sm font-bold transition-colors flex items-center gap-1.5 whitespace-nowrap ${view === 'config' ? 'text-white bg-white/5 px-2 py-1.5 rounded-xl border border-white/10' : 'text-slate-400 hover:text-white px-2 py-1.5'}`}
                        >
                            <Settings className="w-4 h-4 text-slate-400" />
                            <span className="hidden lg:inline">Config</span>
                        </button>
                    </nav>

                    {/* Header Action: NLE Shortcuts Reference */}
                    <button
                        onClick={() => setShowNleShortcutsModal(true)}
                        title="Open NLE Keyboard Shortcuts & Studio Hotkeys (?)"
                        className="order-2 md:order-3 flex items-center gap-1.5 text-xs font-bold text-indigo-300 hover:text-white hover:bg-indigo-500/20 px-2.5 py-1.5 rounded-xl border border-indigo-500/20 transition-all shrink-0 ml-1"
                    >
                        <Keyboard className="w-4 h-4 text-indigo-400" />
                        <span className="hidden md:inline">Shortcuts</span>
                        <kbd className="hidden lg:inline px-1.5 py-0.5 rounded bg-indigo-950/70 border border-indigo-500/30 text-[10px] text-indigo-300 font-mono">?</kbd>
                    </button>

                    {/* Header Action: Graceful Shutdown */}
                    <button
                        onClick={() => setShowShutdownModal(true)}
                        title="Shut down CineMatrix Studio application & backend server"
                        className="order-2 md:order-4 flex items-center gap-1.5 text-xs font-bold text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 px-2.5 py-1.5 rounded-xl border border-rose-500/20 transition-all shrink-0 ml-1"
                    >
                        <Power className="w-4 h-4" />
                        <span className="hidden sm:inline">Shutdown</span>
                    </button>
                </div>
            </header>

            {/* Main Application Container */}
            <main className="flex-1 max-w-7xl mx-auto px-4 py-6 w-full">
                {view === 'home' && (
                    <div className="space-y-6 animate-in fade-in duration-500">
                        <section className="space-y-6">
                            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                                <div>
                                    <h1 className="text-2xl font-black tracking-tight text-white">User Projects</h1>
                                    <p className="text-sm text-slate-400">Your screenplays, storyboards, and working projects.</p>
                                </div>

                                <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:justify-end">
                                    <button
                                        onClick={() => setView('examples')}
                                        className="w-full sm:w-auto justify-center bg-slate-800 hover:bg-slate-700 text-slate-200 px-4 py-2.5 rounded-xl font-bold transition-all flex items-center gap-2 text-sm border border-white/10"
                                    >
                                        <BookOpen className="w-4 h-4" />
                                        <span>Browse Templates</span>
                                    </button>
                                    <button
                                        onClick={handleCreateProject}
                                        className="w-full sm:w-auto justify-center bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2.5 rounded-xl font-bold transition-all shadow-xl shadow-indigo-500/20 flex items-center gap-2 text-sm"
                                    >
                                        <Plus className="w-4 h-4" />
                                        <span>New Project</span>
                                    </button>
                                </div>
                            </div>

                            {projectLoadError && (
                                <ApiErrorNotice
                                    message={`Unable to load projects. ${projectLoadError}`}
                                    onRetry={loadProjects}
                                    retryLabel="Retry project list"
                                />
                            )}

                            {projectLoadError ? null : projects.length === 0 && !loadingProjects ? (
                                <div className="text-center py-16 rounded-3xl border border-dashed border-white/10 bg-slate-900/20 space-y-3">
                                    <Film className="w-10 h-10 text-slate-700 mx-auto" />
                                    <h2 className="text-lg font-bold text-white">No User Projects Yet</h2>
                                    <p className="text-sm text-slate-400">Create a new project or copy a sample from Browse Templates.</p>
                                </div>
                            ) : (
                                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                                    {/* Existing Projects */}
                                    {projects.map((project) => (
                                        <ProjectCard
                                            key={project.id}
                                            project={project}
                                            onOpen={(id) => handleSelectProject(id, 'gallery')}
                                            onDelete={handleDeleteProject}
                                            onExportPdf={handleExportDirectPdf}
                                        />
                                    ))}
                               </div>
                            )}
                        </section>
                    </div>
                )}

                {/* Guided 6-Stage All-Acts Production Pipeline Rail (PROD-01) */}
                {projectId && ['upload', 'story_doctor', 'characters', 'gallery', 'table_read', 'graphic_novel'].includes(view) && (
                    <ProductionPipelineRail
                        projectId={projectId}
                        currentView={view as PipelineStageView}
                        onNavigate={(target) => {
                            setFocusedSceneNumber(undefined);
                            setView(target);
                        }}
                    />
                )}

                {view === 'examples' && (
                    <ExampleScriptsHub
                        onSelectExample={handleExampleSelected}
                        currentProjectId={projectId}
                    />
                )}

                {view === 'upload' && projectId && (
                    <ScriptUploader projectId={projectId} onUploadSuccess={handleUploadSuccess} />
                )}

                {view === 'config' && (
                    <Configuration onSave={handleConfigSave} />
                )}

                {view === 'gallery' && projectId && (
                    <StoryboardGallery
                        projectId={projectId}
                        config={config}
                        focusSceneNumber={focusedSceneNumber}
                    />
                )}

                {view === 'characters' && (
                    <CharacterLibraryView projectId={projectId} />
                )}

                {view === 'story_doctor' && (
                    <StoryDoctorView
                        projectId={projectId}
                        onJumpToScene={(sceneNum, targetView) => {
                            setFocusedSceneNumber(sceneNum);
                            setView(targetView);
                        }}
                    />
                )}

                {view === 'table_read' && (
                    <TableReadStudio
                        projectId={projectId}
                        initialSceneNumber={focusedSceneNumber}
                    />
                )}

                {view === 'graphic_novel' && (
                    <GraphicNovelStudio projectId={projectId} />
                )}
            </main>

            {/* Footer with Covenant & 10 Laws Attribution */}
            <footer className="border-t border-white/5 py-8 mt-auto">
                <div className="max-w-7xl mx-auto px-4 space-y-4">
                    <div className="text-center py-2 border-b border-white/5">
                        <blockquote className="text-slate-400 text-xs italic">
                            &ldquo;Every element is used because the story demands it &mdash; not as a syntax exercise.&rdquo;
                        </blockquote>
                        <cite className="text-[9px] font-bold uppercase tracking-widest text-indigo-300 mt-1 block not-italic">
                            — ACS4.6 &nbsp;&middot;&nbsp; Anthropic Claude Sonnet 4.6
                        </cite>
                    </div>
                    <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-slate-400">
                        <div className="flex items-center gap-2">
                            <Clapperboard className="w-4 h-4 text-indigo-500" />
                            <span className="font-bold text-slate-400">CineMatrix Studio</span>
                            <span>&middot; Oscar / Level 3 Presentation Suite</span>
                        </div>
                        <div>
                            Governed by Kirk LaSalle&rsquo;s Permanent Active Directives (The 10 Laws)
                        </div>
                        <div>
                            &copy; {new Date().getFullYear()} CineMatrix Studio
                        </div>
                    </div>
                </div>
            </footer>

            {/* Shutdown Confirmation Modal */}
            <ShutdownModal
                isOpen={showShutdownModal}
                onClose={() => setShowShutdownModal(false)}
                onShutdownComplete={() => {
                    setShowShutdownModal(false);
                    setIsShutDown(true);
                }}
            />

            {/* NLE Keyboard Shortcuts Reference Modal */}
            <NleShortcutsModal
                isOpen={showNleShortcutsModal}
                onClose={() => setShowNleShortcutsModal(false)}
            />

            {/* Floating Debug Button */}
            <button
                onClick={copyDebugInfo}
                title="Copy Debug Info"
                aria-label="Copy debug information"
                className="fixed bottom-6 right-6 p-3.5 bg-rose-600 hover:bg-rose-700 rounded-full shadow-2xl transition-all z-50 flex items-center gap-2 group"
            >
                <Bug className="w-5 h-5 text-white" />
                <span className="hidden group-hover:inline text-white text-xs font-bold">Copy Debug</span>
            </button>

            {/* Error Toast */}
            {globalErrors.length > 0 && (
                <div role="status" aria-live="polite" aria-label="Recent application messages" className="fixed bottom-24 right-6 bg-rose-500/90 text-white p-4 rounded-xl shadow-lg max-w-sm text-sm z-50">
                    <div className="flex items-center justify-between gap-4 font-bold mb-2">
                        <span>Recent Messages</span>
                        <button
                            type="button"
                            aria-label="Dismiss recent messages"
                            onClick={() => setGlobalErrors([])}
                            className="rounded px-2 py-1 hover:bg-white/10"
                        >
                            Dismiss
                        </button>
                    </div>
                    <div className="space-y-1 max-h-32 overflow-y-auto text-xs">
                        {globalErrors.slice(-5).map((err, i) => (
                            <div key={i} className="opacity-80">{err}</div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    )
}

export default App
