import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import Navbar from "../components/navbar";

const renderWithRouter = (ui) =>
  render(<MemoryRouter initialEntries={["/"]}>{ui}</MemoryRouter>);

test("has all expected nav tabs", () => {
  renderWithRouter(<Navbar />);
  ["Home","About","Foods","Brands","Ingredients"].forEach(text => {
    expect(screen.getByRole("link", { name: text })).toBeInTheDocument();
  });
});

test("all nav links have correct href", () => {
  renderWithRouter(<Navbar />);
  expect(screen.getByRole("link", { name: "Home" })).toHaveAttribute("href", "/");
  expect(screen.getByRole("link", { name: "About" })).toHaveAttribute("href", "/about");
  expect(screen.getByRole("link", { name: "Foods" })).toHaveAttribute("href", "/foods");
  expect(screen.getByRole("link", { name: "Brands" })).toHaveAttribute("href", "/brands");
  expect(screen.getByRole("link", { name: "Ingredients" })).toHaveAttribute("href", "/ingredients");
});
