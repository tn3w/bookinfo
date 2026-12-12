use serde::de::IgnoredAny;
use serde::{Deserialize, Deserializer, Serialize};
use serde_json::Number;

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct AuthorRef {
    pub id: u32,
    pub name: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Stats {
    pub readers: u32,
    pub ratings: u32,
    #[serde(default, deserialize_with = "rating")]
    pub rating: Option<f64>,
    pub editions: u32,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Book {
    pub id: u32,
    pub language: String,
    pub title: String,
    pub subtitle: Option<String>,
    pub authors: Vec<AuthorRef>,
    pub year: Option<i32>,
    /// Whether [`Client::cover_url`](crate::Client::cover_url) has an image.
    #[serde(default, deserialize_with = "present")]
    pub cover: bool,
    pub stats: Option<Stats>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Text {
    pub language: String,
    pub text: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Tag {
    pub slug: String,
    pub label: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct CatalogueTag {
    pub slug: String,
    pub label: String,
    pub category: String,
    pub works: u32,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Contributor {
    pub role: String,
    pub name: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Link {
    pub label: String,
    pub url: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Award {
    pub name: String,
    pub result: Option<String>,
    pub year: Option<i32>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Adaptation {
    pub title: String,
    pub medium: Option<String>,
    pub year: Option<i32>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct RelatedWork {
    pub title: String,
    pub relation: Option<String>,
}

/// The place of a book in its series.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct SeriesPlace {
    pub id: u32,
    pub name: String,
    pub position: u32,
    /// Work id of the volume before.
    pub previous: Option<u32>,
    /// Work id of the volume after.
    pub next: Option<u32>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Edition {
    pub isbn: Option<String>,
    pub year: Option<i32>,
    pub publisher: Option<String>,
    #[serde(default)]
    pub formats: Vec<String>,
    pub language: Option<String>,
    pub price: Option<String>,
    /// Open Library cover id.
    pub cover: Option<u32>,
    pub identifier: Option<String>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Price {
    pub amount: String,
    pub currency: String,
    pub date: String,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Offer {
    pub store: String,
    pub url: String,
    pub price: Option<Price>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct LanguageTitle {
    pub language: String,
    pub title: String,
}

/// A book with everything known about it.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[serde(default)]
#[non_exhaustive]
pub struct Work {
    #[serde(flatten)]
    pub book: Book,
    pub languages: Vec<LanguageTitle>,
    pub description: Option<Text>,
    pub translated: bool,
    pub descriptions: Vec<Text>,
    pub titles: Vec<Text>,
    pub original_title: Option<String>,
    pub original_language: Option<String>,
    pub first_published: Option<i32>,
    pub tags: Vec<Tag>,
    pub series: Option<SeriesPlace>,
    pub translators: Vec<String>,
    pub contributors: Vec<Contributor>,
    pub identifiers: Vec<String>,
    pub isbns: Vec<String>,
    pub editions: Vec<Edition>,
    pub form: Option<String>,
    pub audience: Option<String>,
    pub pages: Option<u32>,
    pub words: Option<u32>,
    pub narration: Option<String>,
    pub pace: Option<String>,
    pub settings: Vec<String>,
    pub periods: Vec<String>,
    pub characters: Vec<String>,
    pub content_notes: Vec<String>,
    pub adaptations: Vec<Adaptation>,
    pub related: Vec<RelatedWork>,
    pub awards: Vec<Award>,
    pub links: Vec<Link>,
    pub buy: Vec<Offer>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Suggestion {
    /// `author` or `work`.
    pub kind: String,
    pub id: u32,
    pub label: String,
    pub language: Option<String>,
    pub author: Option<String>,
    pub year: Option<i32>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct IsbnCheck {
    pub valid: bool,
    pub isbn13: Option<String>,
    pub isbn10: Option<String>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct SeriesHit {
    pub id: u32,
    pub name: String,
    pub language: String,
    pub volumes: u32,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Volume {
    #[serde(flatten)]
    pub book: Book,
    pub position: u32,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Series {
    pub id: u32,
    pub name: String,
    pub language: String,
    pub works: Vec<Volume>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct AuthorHit {
    pub id: u32,
    pub name: String,
    pub works: u32,
    pub born: Option<i32>,
    /// Whether [`Client::photo_url`](crate::Client::photo_url) has an image.
    #[serde(default, deserialize_with = "present")]
    pub photo: bool,
}

/// An author with everything known about them.
#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[serde(default)]
#[non_exhaustive]
pub struct Author {
    pub id: u32,
    pub name: String,
    pub work_count: u32,
    pub names: Vec<String>,
    pub legal_name: Option<String>,
    pub born: Option<i32>,
    pub died: Option<i32>,
    pub birth_date: Option<String>,
    pub death_date: Option<String>,
    pub birthplace: Option<String>,
    pub deathplace: Option<String>,
    pub bio: Option<String>,
    pub translated: bool,
    pub bios: Vec<Text>,
    /// Whether [`Client::photo_url`](crate::Client::photo_url) has an image.
    #[serde(deserialize_with = "present")]
    pub photo: bool,
    pub identifiers: Vec<String>,
    pub nationality: Vec<String>,
    pub occupations: Vec<String>,
    pub education: Vec<String>,
    pub writing_languages: Vec<String>,
    pub influences: Vec<String>,
    pub movements: Vec<String>,
    pub awards: Vec<Award>,
    pub links: Vec<Link>,
}

#[derive(Clone, Debug, Default, Deserialize, PartialEq, Serialize)]
#[non_exhaustive]
pub struct Language {
    pub code: String,
    pub name: String,
    pub works: u32,
}

/// Flattened floats only parse as [`Number`] when serde_json has arbitrary precision.
fn rating<'de, D: Deserializer<'de>>(deserializer: D) -> Result<Option<f64>, D::Error> {
    let number = Option::<Number>::deserialize(deserializer)?;
    Ok(number.and_then(|number| number.as_f64()))
}

/// Images are only mentioned when they exist, as `true` or as their address.
fn present<'de, D: Deserializer<'de>>(deserializer: D) -> Result<bool, D::Error> {
    IgnoredAny::deserialize(deserializer).map(|_| true)
}
