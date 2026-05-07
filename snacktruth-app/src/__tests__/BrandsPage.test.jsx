// Mock ModelPageLayout (no JSX, mock* locals)

jest.mock("../components/ModelPageLayout", () => {
  const React = require("react");
  const el = React.createElement;
  function MockModelPage(props) {
    const mockTitle = props.title;
    const mockTotalInstances = props.totalInstances;
    const mockChildren = props.children;
    return el(
      "div",
      null,
      el("h1", null, mockTitle),
      el("div", { "data-testid": "total" }, String(mockTotalInstances)),
      el("div", { "data-testid": "content" }, mockChildren)
    );
  }
  return { __esModule: true, default: MockModelPage };
});


jest.mock("../components/SortAndFilterPlaceholder", () => {
  const React = require("react");
  return { __esModule: true, default: () => React.createElement("div", { "data-testid": "filters" }, "filters") };
});


jest.mock("../components/Pagination", () => {
  const React = require("react");
  return { __esModule: true, default: () => React.createElement("div", { "data-testid": "pagination" }, "pagination") };
});

// Mock the data layer used by BrandsPage
jest.mock("../services/brand", () => ({ __esModule: true, getBrands: jest.fn() }));

const { getBrands } = require("../services/brand");

import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import BrandsPage from "../pages/Models/BrandsPage";


const mockBrands = [
  { id: "b1", name: "Brand 1" },
  { id: "b2", name: "Brand 2" },
  { id: "b3", name: "Brand 3" },
  { id: "b4", name: "Brand 4" },
  { id: "b5", name: "Brand 5" },
];

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={["/brands"]}>
      <BrandsPage />
    </MemoryRouter>
  );

beforeEach(() => {
  jest.clearAllMocks();
  getBrands.mockResolvedValue({
    items: mockBrands,
    pages: 1,
    total: mockBrands.length,
  });
});


test("shows the 'Brands' heading and total number of instances", async () => {
  renderPage();
  expect(await screen.findByRole("heading", { name: /brands/i })).toBeInTheDocument();
  expect(await screen.findByTestId("total")).toHaveTextContent(String(mockBrands.length));
});

test("has all brands and cards with names", async () => {
  renderPage();
  await screen.findByText("Brand 1"); 
  mockBrands.forEach((b) => {
    expect(screen.getByText(b.name)).toBeInTheDocument();
  });

  const links = screen.getAllByRole("link");
  expect(links).toHaveLength(mockBrands.length);
});

test("each brands has right link", async () => {
  renderPage();
  await screen.findByText("Brand 1");

  for (const b of mockBrands) {

    const link = screen.getByRole("link", { name: new RegExp(`\\b${b.name}\\b`, "i") });
    expect(link).toHaveAttribute("href", `/brands/${b.id}`);

  }
});
