import React from 'react';
import { CheckCircle2, AlertTriangle } from 'lucide-react';

const ConstraintCard = ({ result }) => {
  const isOk = result?.constraints_ok;
  return (
    <div className={`mt-2 p-3 rounded-xl border flex items-center gap-3 ${
      isOk ? 'bg-green-50 border-green-100 text-green-700' : 'bg-red-50 border-red-100 text-red-700'
    }`}>
      {isOk ? <CheckCircle2 size={18} /> : <AlertTriangle size={18} />}
      <span className="text-xs font-semibold">
        {isOk ? 'All Constraints Satisfied' : 'Constraint Violations Detected'}
      </span>
    </div>
  );
};

export default ConstraintCard;
