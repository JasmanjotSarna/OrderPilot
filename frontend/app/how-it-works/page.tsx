"use client";
import { PublicFooter, PublicNav } from "../../components/public-shell";
import { ScrollStory } from "../../components/scroll-story";

export default function HowItWorksPage() {
  return (
    <div className="min-h-screen bg-[#080B12] text-white">
      <PublicNav />
      <ScrollStory />
      <PublicFooter />
    </div>
  );
}
