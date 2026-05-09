
import React from 'react';
import { Calendar } from 'lucide-react';

interface DateRangePickerProps {
    from: string;
    to: string;
    onChange: (from: string, to: string) => void;
}

const DateRangePicker: React.FC<DateRangePickerProps> = ({ from, to, onChange }) => {
    return (
        <div className="flex items-center gap-2 bg-[#111114] border border-zinc-800 rounded-xl px-3 py-1.5 transition-all focus-within:ring-2 focus-within:ring-blue-500/50">
            <Calendar className="h-4 w-4 text-zinc-500" />
            <div className="flex items-center gap-2 text-xs font-medium text-zinc-300">
                <input
                    type="date"
                    value={from}
                    onChange={(e) => onChange(e.target.value, to)}
                    className="bg-transparent border-none outline-none text-white cursor-pointer [color-scheme:dark]"
                />
                <span className="text-zinc-600">to</span>
                <input
                    type="date"
                    value={to}
                    onChange={(e) => onChange(from, e.target.value)}
                    className="bg-transparent border-none outline-none text-white cursor-pointer [color-scheme:dark]"
                />
            </div>
        </div>
    );
};

export default DateRangePicker;
