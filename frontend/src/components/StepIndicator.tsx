import { Check } from "lucide-react";
import clsx from "clsx";

interface Step {
  label: string;
  description: string;
}

interface StepIndicatorProps {
  steps: Step[];
  currentStep: number;
}

export default function StepIndicator({ steps, currentStep }: StepIndicatorProps) {
  return (
    <nav className="flex items-center gap-1 sm:gap-3 w-full overflow-x-auto py-1" id="step-indicator" aria-label="Analysis progress">
      {steps.map((step, index) => {
        const isCompleted = index < currentStep;
        const isActive = index === currentStep;
        const isPending = index > currentStep;

        return (
          <div key={step.label} className="flex items-center gap-2 flex-1 min-w-0">
            {/* Step circle */}
            <div
              className={clsx(
                "flex items-center justify-center w-8 h-8 rounded-full text-xs font-bold flex-shrink-0 transition-all duration-300 shadow-xs",
                isCompleted && "bg-teal-50 text-teal-700 border border-teal-300",
                isActive && "bg-gradient-to-r from-teal-600 to-emerald-600 text-white shadow-md shadow-teal-600/30 scale-105",
                isPending && "bg-slate-100 border border-slate-200 text-slate-400",
              )}
            >
              {isCompleted ? <Check className="w-4 h-4 text-teal-600 font-bold" /> : index + 1}
            </div>

            {/* Label */}
            <div className="min-w-0 hidden sm:block">
              <p
                className={clsx(
                  "text-xs font-bold truncate transition-colors duration-300",
                  isActive ? "text-teal-700" : isCompleted ? "text-teal-900" : "text-slate-500",
                )}
              >
                {step.label}
              </p>
              <p className="text-[10px] font-medium truncate text-slate-500">
                {step.description}
              </p>
            </div>

            {/* Connector line */}
            {index < steps.length - 1 && (
              <div className="flex-1 min-w-4 h-0.5 mx-1 rounded-full" style={{
                background: isCompleted
                  ? "linear-gradient(90deg, #0d9488, #10b981)"
                  : "#e2e8f0",
              }} />
            )}
          </div>
        );
      })}
    </nav>
  );
}
