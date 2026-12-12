export interface User {
  id: number;
  email: string;
  full_name: string;
  preferred_bank: string | null;
  is_active: boolean;
  created_at: string;
}

export interface OfferEligibilityInput {
  bank_name?: string | null;
  card_type?: string | null;
  coupon_code?: string | null;
  has_exchange_device: boolean;
  exchange_device_value: number;
  prefer_emi: boolean;
  emi_tenure_months?: number | null;
  memberships: string[];
}

export interface AppliedOfferDetail {
  offer_id: number;
  offer_type: string;
  title: string;
  discount_amount: string;
  eligible: boolean;
  reason: string;
  applied: boolean;
}

export interface EffectivePriceBreakdown {
  mrp: string;
  selling_price: string;
  total_offer_savings: string;
  exchange_deduction: string;
  effective_price: string;
  estimated_monthly_emi: string | null;
  applied_offers: AppliedOfferDetail[];
  ineligible_offers: AppliedOfferDetail[];
}

export interface RetailerOfferComparisonItem {
  retailer_product_id: number;
  retailer_slug: string;
  retailer_name: string;
  external_sku: string;
  title_on_retailer: string;
  product_url: string;
  in_stock: boolean;
  rating: string | null;
  review_count: number;
  data_source_mode: string;
  last_synced_at: string;
  match_confidence: number;
  pricing: EffectivePriceBreakdown;
}

export interface ProductVariantSummary {
  id: number;
  product_id: number;
  canonical_name: string;
  brand: string;
  category: string;
  model_number: string | null;
  gtin: string | null;
  image_url: string | null;
  variant_name: string;
  color: string | null;
  storage: string | null;
  ram: string | null;
  size: string | null;
}

export interface ComparisonResponse {
  input_url: string;
  detected_retailer: string;
  detected_sku: string;
  product: ProductVariantSummary;
  best_deal: RetailerOfferComparisonItem | null;
  comparisons: RetailerOfferComparisonItem[];
  data_notice: string;
  cached: boolean;
}

export interface PricePoint {
  recorded_at: string;
  mrp: string;
  selling_price: string;
}

export interface RetailerPriceHistorySeries {
  retailer_slug: string;
  retailer_name: string;
  data_source_mode: string;
  points: PricePoint[];
}

export interface PriceHistoryResponse {
  product_variant_id: number;
  canonical_name: string;
  variant_name: string;
  lowest_recorded_price: string | null;
  highest_recorded_price: string | null;
  series: RetailerPriceHistorySeries[];
}

export interface CatalogItem {
  product_variant_id: number;
  canonical_name: string;
  brand: string;
  category: string;
  variant_name: string;
  image_url: string | null;
  lowest_selling_price: string | null;
  retailer_count: number;
  sample_url: string | null;
}

export interface WishlistItem {
  id: number;
  product_variant_id: number;
  canonical_name: string;
  variant_name: string;
  brand: string;
  image_url: string | null;
  lowest_current_price: string | null;
  notes: string | null;
  created_at: string;
}

export interface PriceAlert {
  id: number;
  product_variant_id: number;
  canonical_name: string;
  variant_name: string;
  target_price: string;
  current_lowest_price: string | null;
  is_active: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

export interface AlertNotification {
  id: number;
  price_alert_id: number;
  triggered_price: string;
  retailer_name: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface SearchHistoryItem {
  id: number;
  query_input: string;
  detected_retailer: string | null;
  resolved_product_id: number | null;
  created_at: string;
}

export interface DashboardSummary {
  wishlist_count: number;
  active_alerts_count: number;
  unread_notifications_count: number;
  recent_searches_count: number;
  wishlists: WishlistItem[];
  alerts: PriceAlert[];
  notifications: AlertNotification[];
  recent_searches: SearchHistoryItem[];
}
