import React, { useState } from 'react';
import { Activity, ArrowRight, CheckCircle2, Info, Shield, Sparkles, XCircle, Zap } from 'lucide-react';

export interface ImageGenAttempt {
    model: string;
    status: 'success' | 'failed';
    reason?: string;
    note?: string;
}

export interface ImageGenNotification {
    frameId: string;
    modelUsed: string;
    provider: string;
    attempts: ImageGenAttempt[];
    visible: boolean;
}

export interface ImageModelInfo {
    name: string;
    status: string;
    tier: string;
}

export interface ImageStatus {
    ready: boolean;
    provider: string;
    text_model?: string;
    tier: string;
    message: string;
    models_available: ImageModelInfo[];
}

interface StoryboardImageStatusProps {
    imageStatus: ImageStatus | null;
    notification: ImageGenNotification | null;
    showTelemetry: boolean;
    onDismissNotification: () => void;
}

export const StoryboardImageStatus: React.FC<StoryboardImageStatusProps> = ({
    imageStatus,
    notification,
    showTelemetry,
    onDismissNotification,
}) => {
    const [showModelPanel, setShowModelPanel] = useState(false);
    const guaranteedModel = imageStatus?.models_available.find(model => model.status === 'ready');
    const paidModels = imageStatus?.models_available.filter(model => model.tier !== 'free') ?? [];

    return (
        <>
            {showTelemetry && imageStatus && (
                <div className="mb-8 rounded-2xl border border-white/5 bg-slate-900/60 backdrop-blur-lg overflow-hidden">
                    <div className="flex items-center justify-between px-5 py-3 border-b border-white/5">
                        <div className="flex items-center gap-3">
                            <div className={`w-2.5 h-2.5 rounded-full ${imageStatus.ready ? 'bg-emerald-400 shadow-lg shadow-emerald-500/40 animate-pulse' : 'bg-rose-400'}`} />
                            <span className="text-sm font-bold text-white">
                                Image Generation {imageStatus.ready ? 'Ready' : 'Unavailable'}
                            </span>
                            <span className="text-[10px] font-bold uppercase tracking-widest px-2 py-0.5 rounded-md bg-white/5 text-slate-400">
                                {imageStatus.provider}
                            </span>
                        </div>
                        <button
                            type="button"
                            onClick={() => setShowModelPanel(!showModelPanel)}
                            aria-expanded={showModelPanel}
                            aria-controls="image-model-chain"
                            className="text-xs font-bold text-slate-500 hover:text-white transition-colors flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-white/5"
                        >
                            <Activity className="w-3 h-3" />
                            {showModelPanel ? 'Hide' : 'Show'} Model Chain
                        </button>
                    </div>

                    {showModelPanel && (
                        <div id="image-model-chain" className="px-5 py-4 space-y-3 border-b border-white/5 animate-in slide-in-from-top-2 duration-300">
                            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
                                Image Model Priority Chain
                            </p>
                            <div className="flex flex-wrap items-center gap-2">
                                {imageStatus.models_available.map((model, idx) => (
                                    <React.Fragment key={model.name}>
                                        <div className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold ${
                                            model.status === 'ready'
                                                ? 'bg-emerald-500/10 border border-emerald-500/20 text-emerald-300'
                                                : 'bg-white/5 border border-white/5 text-slate-400'
                                        }`}>
                                            {model.status === 'ready' ? (
                                                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                                            ) : (
                                                <Zap className="w-3.5 h-3.5 text-slate-500" />
                                            )}
                                            <span>{model.name}</span>
                                            <span className={`text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded-md ${
                                                model.tier === 'free' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-indigo-500/20 text-indigo-400'
                                            }`}>
                                                {model.tier}
                                            </span>
                                        </div>
                                        {idx < imageStatus.models_available.length - 1 && (
                                            <ArrowRight className="w-3 h-3 text-slate-700 flex-shrink-0" />
                                        )}
                                    </React.Fragment>
                                ))}
                            </div>
                        </div>
                    )}

                    <div className="flex items-center justify-between px-5 py-2.5">
                        <div className="flex items-center gap-3 text-xs text-slate-400">
                            <Shield className="w-3.5 h-3.5 text-emerald-500" />
                            <span>
                                {guaranteedModel
                                    ? <><span className="text-emerald-400 font-bold">{guaranteedModel.name}</span> guaranteed fallback</>
                                    : 'No guaranteed model'
                                }
                                {paidModels.length > 0 && (
                                    <> · {paidModels.length} premium model{paidModels.length > 1 ? 's' : ''} in chain</>
                                )}
                            </span>
                        </div>
                        <span className="text-[10px] font-bold text-emerald-500 flex items-center gap-1">
                            <CheckCircle2 className="w-3 h-3" />
                            IMAGES WILL GENERATE
                        </span>
                    </div>
                </div>
            )}

            {notification?.visible && (
                <div role="status" aria-live="polite" className="fixed bottom-6 right-6 z-50 max-w-md animate-in slide-in-from-bottom-4 fade-in duration-500">
                    <div className={`rounded-2xl border backdrop-blur-xl shadow-2xl overflow-hidden ${
                        notification.modelUsed === 'Pollinations.ai'
                            ? 'bg-amber-950/90 border-amber-500/30 shadow-amber-500/10'
                            : 'bg-emerald-950/90 border-emerald-500/30 shadow-emerald-500/10'
                    }`}>
                        <div className={`px-5 py-3 flex items-center justify-between border-b ${
                            notification.modelUsed === 'Pollinations.ai' ? 'border-amber-500/20' : 'border-emerald-500/20'
                        }`}>
                            <div className="flex items-center gap-2.5">
                                {notification.modelUsed === 'Pollinations.ai' ? (
                                    <div className="w-7 h-7 rounded-full bg-amber-500/20 flex items-center justify-center">
                                        <Info className="w-4 h-4 text-amber-400" />
                                    </div>
                                ) : (
                                    <div className="w-7 h-7 rounded-full bg-emerald-500/20 flex items-center justify-center">
                                        <Sparkles className="w-4 h-4 text-emerald-400" />
                                    </div>
                                )}
                                <span className={`text-sm font-bold ${
                                    notification.modelUsed === 'Pollinations.ai' ? 'text-amber-200' : 'text-emerald-200'
                                }`}>
                                    {notification.modelUsed === 'Pollinations.ai' ? 'Model Fallback Active' : 'Image Generated'}
                                </span>
                            </div>
                            <button
                                type="button"
                                onClick={onDismissNotification}
                                aria-label="Dismiss image generation notification"
                                className="text-slate-400 hover:text-white transition-colors text-xs font-bold px-2 py-1 rounded-lg hover:bg-white/5"
                            >
                                <span aria-hidden="true">✕</span>
                            </button>
                        </div>

                        <div className="px-5 py-4 space-y-2.5">
                            <p className="text-[11px] font-bold uppercase tracking-widest text-slate-400 mb-3">
                                Model Resolution Chain
                            </p>
                            {notification.attempts.map((attempt, idx) => (
                                <div key={`${attempt.model}-${idx}`} className="flex items-center gap-3">
                                    {attempt.status === 'success' ? (
                                        <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                                    ) : (
                                        <XCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                                    )}
                                    <div className="flex-1 min-w-0">
                                        <span className={`text-sm font-semibold ${
                                            attempt.status === 'success' ? 'text-white' : 'text-slate-400 line-through'
                                        }`}>
                                            {attempt.model}
                                        </span>
                                        {attempt.reason && (
                                            <p className="text-[11px] text-rose-300 truncate mt-0.5">{attempt.reason}</p>
                                        )}
                                        {attempt.note && (
                                            <p className="text-[11px] text-emerald-300 mt-0.5">{attempt.note}</p>
                                        )}
                                    </div>
                                    {idx < notification.attempts.length - 1 && attempt.status === 'failed' && (
                                        <ArrowRight className="w-3 h-3 text-slate-400 flex-shrink-0" />
                                    )}
                                </div>
                            ))}
                        </div>

                        <div className={`px-5 py-3 border-t ${
                            notification.modelUsed === 'Pollinations.ai'
                                ? 'border-amber-500/20 bg-amber-950/50'
                                : 'border-emerald-500/20 bg-emerald-950/50'
                        }`}>
                            <p className="text-[11px] text-slate-400">
                                {notification.modelUsed === 'Pollinations.ai' ? (
                                    <>Rendered via <span className="font-bold text-amber-300">Pollinations.ai</span> — free community generation. Enable a paid image model for higher quality.</>
                                ) : (
                                    <>Rendered via <span className="font-bold text-emerald-300">{notification.provider}</span> using <span className="font-bold text-emerald-300">{notification.modelUsed}</span></>
                                )}
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
};
