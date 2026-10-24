import React from 'react';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'subtle' | 'solid' | 'outline' | 'success' | 'warning' | 'error' | 'brand';
  size?: 'sm' | 'md';
  children: React.ReactNode;
}

export function Badge({
  variant = 'subtle',
  size = 'md',
  className = '',
  children,
  ...props
}: BadgeProps) {
  const baseClasses = 'inline-flex items-center gap-1 font-medium select-none border transition-colors';

  const variantClasses = {
    subtle: 'bg-[#F3F4F6] text-[#374151] border-[#E5E7EB]',
    solid: 'bg-[#252B33] text-white border-transparent',
    outline: 'bg-white text-[#17191C] border-[#E5E7EB]',
    success: 'bg-[#F0FDF4] text-[#15803D] border-[#DCFCE7]',
    warning: 'bg-[#FFFBEB] text-[#D97706] border-[#FEF3C7]',
    error: 'bg-[#FEF2F2] text-[#DC2626] border-[#FEE2E2]',
    brand: 'bg-[#F4F5F7] text-[#17191C] border-[#E5E7EB]',
  }[variant];

  const sizeClasses = {
    sm: 'px-1.5 py-0.2 text-[10px] rounded-[5px]',
    md: 'px-2 py-0.5 text-[11px] rounded-[6px]',
  }[size];

  return (
    <span className={`${baseClasses} ${variantClasses} ${sizeClasses} ${className}`} {...props}>
      {children}
    </span>
  );
}
