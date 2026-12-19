import React from 'react';

interface ApiErrorNoticeProps {
    message: string;
    onRetry?: () => void;
    retryLabel?: string;
}

export const ApiErrorNotice: React.FC<ApiErrorNoticeProps> = ({ message, onRetry, retryLabel }) => (
    <div role="alert" aria-live="assertive" className="flex items-center justify-between gap-4 rounded-2xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
        <p>{message}</p>
        {onRetry && (
            <button
                type="button"
                aria-label={retryLabel || 'Retry'}
                onClick={onRetry}
                className="shrink-0 rounded-xl border border-rose-400/30 px-3 py-2 font-bold hover:bg-rose-500/10"
            >
                Retry
            </button>
        )}
    </div>
);
