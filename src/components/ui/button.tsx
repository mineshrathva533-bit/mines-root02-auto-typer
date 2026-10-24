import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'solid' | 'subtle' | 'surface' | 'outline' | 'plain' | 'danger' | 'danger-subtle' | 'success' | 'success-subtle';
  size?: 'sm' | 'md' | 'lg' | 'icon-sm' | 'icon-md';
  children: React.ReactNode;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = 'solid', size = 'md', className = '', children, ...props }, ref) => {
    const baseClasses =
      'inline-flex items-center justify-center font-medium transition-all duration-150 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed select-none active:scale-[0.98] outline-none focus-visible:ring-2 focus-visible:ring-[#252B33] focus-visible:ring-offset-1';

    const variantClasses = {
      solid: 'bg-[#252B33] hover:bg-[#17191C] text-white shadow-xs border border-transparent',
      subtle: 'bg-[#F3F4F6] hover:bg-[#E5E7EB] text-[#17191C] border border-transparent',
      surface: 'bg-white hover:bg-[#F3F4F6] text-[#17191C] border border-[#E5E7EB] shadow-xs hover:border-[#D1D5DB]',
      outline: 'bg-transparent hover:bg-[#F3F4F6] text-[#17191C] border border-[#E5E7EB] hover:border-[#D1D5DB]',
      plain: 'bg-transparent hover:bg-[#F3F4F6] text-[#667085] hover:text-[#17191C] border border-transparent',
      danger: 'bg-[#DC2626] hover:bg-[#B91C1C] text-white shadow-xs border border-transparent',
      'danger-subtle': 'bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626] border border-[#FEE2E2]',
      success: 'bg-[#15803D] hover:bg-[#166534] text-white shadow-xs border border-transparent',
      'success-subtle': 'bg-[#F0FDF4] hover:bg-[#DCFCE7] text-[#15803D] border border-[#DCFCE7]',
    }[variant];

    const sizeClasses = {
      sm: 'h-7 px-2.5 text-[11px] rounded-[6px] gap-1.5',
      md: 'h-8 px-3 text-xs rounded-[8px] gap-2',
      lg: 'h-9 px-4 text-sm rounded-[10px] gap-2.5',
      'icon-sm': 'h-7 w-7 rounded-[6px] p-0',
      'icon-md': 'h-8 w-8 rounded-[8px] p-0',
    }[size];

    return (
      <button
        ref={ref}
        className={`${baseClasses} ${variantClasses} ${sizeClasses} ${className}`}
        {...props}
      >
        {children}
      </button>
    );
  }
);

Button.displayName = 'Button';
