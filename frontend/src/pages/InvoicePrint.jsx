import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { apiRequest } from '../services/api'
import companyLogo from '../assets/images/company-logo.png'
import pakistanStandardLogo from '../assets/images/pakistan-standard.png'

const numberWords = [
  'Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
  'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
  'Seventeen', 'Eighteen', 'Nineteen',
]
const tensWords = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']

function underHundredWords(value) {
  if (value < 20) return numberWords[value]
  const tens = tensWords[Math.floor(value / 10)]
  return `${tens}${value % 10 ? `-${numberWords[value % 10].toLowerCase()}` : ''}`
}

function underThousandWords(value) {
  if (value < 100) return underHundredWords(value)
  const hundreds = `${numberWords[Math.floor(value / 100)]} Hundred`
  const remainder = value % 100
  return remainder ? `${hundreds} and ${underHundredWords(remainder).toLowerCase()} ` : `${hundreds} `
}

function amountInWords(amount) {
  let rupees = Math.max(0, Math.floor(Number(amount) || 0))
  if (!rupees) return 'Zero rupees only.'
  const parts = []
  const crore = Math.floor(rupees / 10000000)
  rupees %= 10000000
  const lakh = Math.floor(rupees / 100000)
  rupees %= 100000
  const thousand = Math.floor(rupees / 1000)
  rupees %= 1000
  if (crore) parts.push(`${underHundredWords(crore)} Crore`)
  if (lakh) parts.push(`${underHundredWords(lakh)} Lac`)
  if (thousand) parts.push(`${underHundredWords(thousand)} Thousand`)
  if (rupees) parts.push(underThousandWords(rupees).trim())
  const sentence = parts.join(' ').replace(/\s+/g, ' ').trim()
  return `${sentence.charAt(0).toUpperCase()}${sentence.slice(1).toLowerCase()} rupees only.`
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString('en-US', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  })
}

function productDescription(item) {
  const variantParts = (item.product_variant || '').split('|').map(part => part.trim())
  const strand = variantParts[0] || item.product_name || ''
  const cableSize = variantParts[1] || ''
  const construction = variantParts[2] || ''
  const colour = variantParts[3] || ''
  const size = cableSize.replace(/\.0\s*mm²/gi, ' mm sq').replace(/mm²/gi, ' mm sq').replace(/\s+/g, ' ').trim()
  const coreMatch = construction.match(/(\d+)/)
  const coreCount = coreMatch ? coreMatch[1] : '1'
  const constructionName = /bare/i.test(construction) ? 'Single'
    : /2 core/i.test(construction) ? 'Double'
      : /3 core/i.test(construction) ? 'Three Core'
        : /4 core/i.test(construction) ? 'Four Core'
          : construction
  return `${coreCount} x ${size} (${strand} ${constructionName}) Cu.PVC/PVC Std. ${colour}`.replace(/\s+/g, ' ').trim()
}

export default function InvoicePrint() {
  const { saleId } = useParams()
  const [invoice, setInvoice] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    apiRequest(`/sales/${saleId}/`)
      .then(setInvoice)
      .catch(err => setError(err.message))
  }, [saleId])

  useEffect(() => {
    if (!invoice) return
    const closeAfterPrint = () => {
      if (window.opener) window.opener.focus()
      window.close()
    }
    window.addEventListener('afterprint', closeAfterPrint)
    const timer = window.setTimeout(() => window.print(), 250)
    return () => {
      window.clearTimeout(timer)
      window.removeEventListener('afterprint', closeAfterPrint)
    }
  }, [invoice])

  if (error) return <div className="invoice-print-error">{error}</div>
  if (!invoice) return <div className="invoice-print-error">Loading invoice...</div>

  const subtotal = Number(invoice.subtotal || 0)
  const discount = Number(invoice.discount || 0)
  const advance = Number(invoice.advance || 0)
  const payable = Number(invoice.payable || 0)

  return (
    <article className="quotation-page printable-bill">
      <header className="quotation-header">
        <img className="logo-placeholder company-logo" src={companyLogo} alt="S.C PAK Cables company logo" />
        <div className="header-copy">
          <div className="company-name">S.C PAK CABLES<span className="registered-mark">R</span></div>
          <div className="company-address">S.C PAK CABLES HOUSE MAIN GT ROAD GUJRANWALA</div>
          <div className="company-phones">
            <span>0300-6485704</span>
            <span>03076485704</span>
            <span>03007413952</span>
          </div>
          <div className="company-tagline">A QUALITY CONSCIOUS COMPANY</div>
        </div>
        <img className="logo-placeholder standards-logo" src={pakistanStandardLogo} alt="Pakistan Standards logo" />
      </header>

      <section className="customer-box" aria-label="Customer information">
        <div><b>Quotation # / Invoice #</b><strong>{invoice.bill_number}</strong></div>
        <div><b>NAME:</b><strong>{invoice.customer?.full_name || invoice.walk_in_name || 'Walk-in Customer'}</strong></div>
        <div><b>Contact No:</b><strong>{invoice.customer?.phone || ''}</strong></div>
        <div><b>DATE:</b><strong>{new Date(invoice.created_at).toLocaleDateString('en-US', {
          weekday: 'long',
          month: 'long',
          day: 'numeric',
          year: 'numeric',
        })}</strong></div>
        <div><b>ADDRESS:</b><strong>{invoice.customer?.address || ''}</strong></div>
      </section>

      <table className="quotation-table">
        <thead><tr><th>SR #</th><th>DESCRIPTION</th><th>QTY</th><th>RATE</th><th>TOTAL (RS)</th></tr></thead>
        <tbody>{invoice.items.map((item, index) => (
          <tr key={`${item.product_name}-${index}`}>
            <td className="sr-cell">{index + 1}</td>
            <td>{productDescription(item)}</td>
            <td className="qty-cell">{item.quantity}</td>
            <td className="rate-cell">{formatNumber(item.unit_price)}</td>
            <td className="total-cell">{formatNumber(item.line_total)}</td>
          </tr>
        ))}</tbody>
      </table>

      <section className="amount-section">
        <div className="amount-words">
          <b>AMOUNT IN WORDS:</b>
          <i>{amountInWords(payable)}</i>
        </div>
        <table className="payment-summary">
          <tbody>
            <tr><th>TOTAL</th><td>{formatNumber(subtotal)}</td></tr>
            <tr><th>Discount</th><td>{formatNumber(discount)}</td></tr>
            <tr><th>ADVANCE</th><td>{formatNumber(advance)}</td></tr>
            <tr><th>PAYABLE</th><td>{formatNumber(payable)}</td></tr>
          </tbody>
        </table>
      </section>

      <section className="terms-section">
        <b>TERMS &amp; CONDITIONS:</b>
        <ul>
          <li>This offer is valid for 5 days thereafter subject to our confirmation.</li>
          <li>Delivery within 5-10 days. (subject to availability).</li>
          <li>25% advance is required to confirm the order.</li>
          <li>If during execution of the contract any changes in legislative, statuary, budgetary or SRO&apos;s, either by FBR or Government Authorities effect the prices of cables, prices are subject to adjustment and revision by the company.</li>
        </ul>
      </section>

      <footer className="quotation-footer">
        Thank you for choosing S.C PAK Cables. Please do not hesitate to contact us if further assistance required.
      </footer>
    </article>
  )
}
