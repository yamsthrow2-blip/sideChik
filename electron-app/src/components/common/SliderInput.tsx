import React from 'react'
import './SliderInput.css'

interface SliderInputProps {
  label: string
  value: number
  onChange: (value: number) => void
  min?: number
  max?: number
  step?: number
  description?: string
  showValue?: boolean
  disabled?: boolean
  className?: string
}

export const SliderInput: React.FC<SliderInputProps> = ({
  label,
  value,
  onChange,
  min = 0,
  max = 100,
  step = 1,
  description,
  showValue = true,
  disabled = false,
  className = ''
}) => {
  const percentage = ((value - min) / (max - min)) * 100

  const getValueLabel = (val: number) => {
    if (max === 100) {
      if (val <= 20) return 'Very Low'
      if (val <= 40) return 'Low'
      if (val <= 60) return 'Moderate'
      if (val <= 80) return 'High'
      return 'Very High'
    }
    return val.toString()
  }

  return (
    <div className={`slider-input ${className}`}>
      <div className="slider-header">
        <label className="slider-label">{label}</label>
        {showValue && (
          <div className="slider-value">
            <span className="value-number">{value}</span>
            <span className="value-label">({getValueLabel(value)})</span>
          </div>
        )}
      </div>
      
      <div className="slider-container">
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          disabled={disabled}
          className="slider"
          style={{
            background: `linear-gradient(to right, #007bff 0%, #007bff ${percentage}%, #e9ecef ${percentage}%, #e9ecef 100%)`
          }}
        />
        <div className="slider-track">
          <div 
            className="slider-fill" 
            style={{ width: `${percentage}%` }}
          />
        </div>
      </div>

      {description && (
        <div className="slider-description">{description}</div>
      )}
    </div>
  )
}