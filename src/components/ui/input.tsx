import React from 'react';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  helperText?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, helperText, className = '', ...props }, ref) => {
    return (
      <div className="w-full">
        {label && (
          <label className="block text-xs font-medium text-[#17191C] mb-1">
            {label}
          </label>
        )}
        <input
          ref={ref}
          className={`w-full h-8 px-2.5 bg-white border border-[#E5E7EB] rounded-[8px] text-xs text-[#17191C] placeholder-[#98A2B3] transition-colors focus:outline-none focus:border-[#374151] focus:ring-1 focus:ring-[#374151] hover:border-[#D1D5DB] disabled:bg-[#F9FAFB] disabled:text-[#98A2B3] disabled:cursor-not-allowed ${className}`}
          {...props}
        />
        {helperText && (
          <p className="text-[11px] text-[#667085] mt-1">{helperText}</p>
        )}
      </div>
    );
  }
);
Input.displayName = 'Input';

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  helperText?: string;
}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, helperText, className = '', children, ...props }, ref) => {
    return (
      <div className="w-full">
        {label && (
          <label className="block text-xs font-medium text-[#17191C] mb-1">
            {label}
          </label>
        )}
        <select
          ref={ref}
          className={`w-full h-8 px-2.5 bg-white border border-[#E5E7EB] rounded-[8px] text-xs text-[#17191C] transition-colors focus:outline-none focus:border-[#374151] focus:ring-1 focus:ring-[#374151] hover:border-[#D1D5DB] cursor-pointer disabled:bg-[#F9FAFB] disabled:text-[#98A2B3] ${className}`}
          {...props}
        >
          {children}
        </select>
        {helperText && (
          <p className="text-[11px] text-[#667085] mt-1">{helperText}</p>
        )}
      </div>
    );
  }
);
Select.displayName = 'Select';

export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  helperText?: string;
}

export const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, helperText, className = '', ...props }, ref) => {
    return (
      <div className="w-full">
        {label && (
          <label className="block text-xs font-medium text-[#17191C] mb-1">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          className={`w-full bg-white border border-[#E5E7EB] rounded-[8px] p-2.5 text-xs text-[#17191C] placeholder-[#98A2B3] transition-colors focus:outline-none focus:border-[#374151] focus:ring-1 focus:ring-[#374151] hover:border-[#D1D5DB] disabled:bg-[#F9FAFB] disabled:text-[#98A2B3] ${className}`}
          {...props}
        />
        {helperText && (
          <p className="text-[11px] text-[#667085] mt-1">{helperText}</p>
        )}
      </div>
    );
  }
);
Textarea.displayName = 'Textarea';
