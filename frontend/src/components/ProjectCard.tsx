import React from 'react';
import { ArrowRight, Download, FileText, Trash2 } from 'lucide-react';
import { SavedProject } from '../types';

interface ProjectCardProps {
    project: SavedProject;
    onOpen: (projectId: string) => void;
    onDelete: (projectId: string, event: React.MouseEvent<HTMLButtonElement>) => void;
    onExportPdf: (projectId: string, projectName: string, event: React.MouseEvent<HTMLButtonElement>) => void;
}

export const ProjectCard: React.FC<ProjectCardProps> = ({ project, onOpen, onDelete, onExportPdf }) => {
    const titleId = `project-title-${project.id}`;

    return (
        <article
            aria-labelledby={titleId}
            className="glass-morphism rounded-3xl border border-white/5 hover:border-indigo-500/40 bg-slate-900/50 p-6 flex flex-col justify-between transition-all hover:translate-y-[-2px] group"
        >
            <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                    <span className="text-[10px] font-black uppercase tracking-widest px-2 py-0.5 rounded-md bg-white/5 text-slate-400">
                        {project.script_format ? project.script_format.toUpperCase() : 'SCREENPLAY'}
                    </span>
                    <button
                        type="button"
                        onClick={(event) => onDelete(project.id, event)}
                        aria-label={`Delete ${project.name}`}
                        className="text-slate-400 hover:text-rose-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-rose-300 p-1.5 rounded-lg hover:bg-rose-500/10 transition-colors"
                    >
                        <Trash2 aria-hidden="true" className="w-4 h-4" />
                    </button>
                </div>

                <div>
                    <h3 id={titleId} className="text-lg font-bold line-clamp-1">
                        <button
                            type="button"
                            onClick={() => onOpen(project.id)}
                            className="text-left text-white group-hover:text-indigo-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-indigo-300 rounded-sm transition-colors"
                        >
                            {project.name}
                        </button>
                    </h3>
                    <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                        {project.description || 'AI analyzed screenplay'}
                    </p>
                </div>

                {project.script_filename && (
                    <div className="flex items-center gap-1.5 text-[11px] text-slate-300 font-mono">
                        <FileText aria-hidden="true" className="w-3.5 h-3.5 text-slate-300" />
                        <span className="truncate">{project.script_filename}</span>
                    </div>
                )}
            </div>

            <div className="pt-4 mt-4 border-t border-white/5 space-y-3">
                <dl aria-label={`${project.name} metrics`} className="grid grid-cols-3 gap-2 text-center">
                    <div className="bg-slate-950/40 rounded-xl p-2">
                        <dt className="text-[9px] font-bold text-slate-400 uppercase tracking-wider">Frames</dt>
                        <dd className="text-sm font-black text-indigo-300">{project.frame_count || 0}</dd>
                    </div>
                    <div className="bg-slate-950/40 rounded-xl p-2">
                        <dt className="text-[9px] font-bold text-slate-400 uppercase tracking-wider">Scenes</dt>
                        <dd className="text-sm font-black text-slate-200">{project.scene_count || 0}</dd>
                    </div>
                    <div className="bg-slate-950/40 rounded-xl p-2">
                        <dt className="text-[9px] font-bold text-slate-400 uppercase tracking-wider">Cast</dt>
                        <dd className="text-sm font-black text-violet-300">{project.character_count || 0}</dd>
                    </div>
                </dl>

                <div className="flex items-center gap-2 pt-1">
                    <button
                        type="button"
                        onClick={() => onOpen(project.id)}
                        className="flex-1 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-200 py-2 rounded-xl text-xs font-bold transition-colors flex items-center justify-center gap-1.5 border border-indigo-500/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-indigo-300"
                    >
                        <span>View Gallery</span>
                        <ArrowRight aria-hidden="true" className="w-3 h-3" />
                    </button>
                    {project.frame_count > 0 && (
                        <button
                            type="button"
                            onClick={(event) => onExportPdf(project.id, project.name, event)}
                            aria-label={`Download storyboard PDF for ${project.name}`}
                            className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl transition-colors border border-white/5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-indigo-300"
                        >
                            <Download aria-hidden="true" className="w-4 h-4" />
                        </button>
                    )}
                </div>
            </div>
        </article>
    );
};
