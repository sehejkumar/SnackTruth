import React from "react";
import { render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

jest.mock("../services/gitlab.jsx", () => ({
  getContributors: jest.fn(),
  getIssues: jest.fn(),
}));
import { getContributors, getIssues } from "../services/gitlab.jsx";
import About from "../pages/About";


const cardFor = (fullName) => {
  const h3 = screen.getByRole("heading", { level: 3, name: new RegExp(`^${fullName}$`, "i") });
  return h3.closest("div"); // this is the MemberCard root
};

const renderPage = () => render(<MemoryRouter><About /></MemoryRouter>);

beforeEach(() => {
  getContributors.mockResolvedValue([]);
  getIssues.mockResolvedValue([]);
  jest.clearAllMocks();
});

test("page has correct headers", () => {
  renderPage();
  expect(screen.getByRole("heading", { name: /about snacktruth/i })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: /project links/i })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: /meet the team/i })).toBeInTheDocument();
 

});

test("commit counts update", async () => {
  getContributors.mockResolvedValue([
    { name: "Sara S", commits: 7 },
    { name: "Kylee S", commits: 6 },
    { name: "Fabian M", commits: 10 },
    { name: "Leul T", commits: 5 },
    { name: "Sehej K", commits: 8 },
  ]);

  getIssues.mockResolvedValue([
    { author: { name: "Sara S" } },
    { author: { name: "Sara S" } },
    { author: { name: "Kylee S" } },
    { author: { name: "Kylee S" } },
    { author: { name: "Kylee S" } },
    { author: { name: "Kylee S" } },
    { author: { name: "Fabian M" } },
    { author: { name: "Fabian M" } },
    { author: { name: "Fabian M" } },
    { author: { name: "Leul T" } },
    { author: { name: "Leul T" } },
    { author: { name: "Leul T" } },
    { author: { name: "Leul T" } },
    { author: { name: "Leul T" } },
    { author: { name: "Leul T" } },
    { author: { name: "Sehej K" } },
    { author: { name: "Sehej K" } },
    { author: { name: "Sehej K" } },
    { author: { name: "Sehej K" } }
    
  ]);

  renderPage();

  await waitFor(() => {
    const sara = within(cardFor("Sara Sandoval"))
    const kylee = within(cardFor("Kylee Sigler"))
    const fabian = within(cardFor("Fabian Medina"))
    const leul = within(cardFor("Leul Teka"))
    const sehej = within(cardFor("Sehej Kumar"))

    expect(sara.getByText(/Commits:/i).parentElement).toHaveTextContent("Commits: 7");
    expect(sara.getByText(/Issues:/i).parentElement).toHaveTextContent("Issues: 2");

    expect(kylee.getByText(/Commits:/i).parentElement).toHaveTextContent("Commits: 6");
    expect(kylee.getByText(/Issues:/i).parentElement).toHaveTextContent("Issues: 4");

    expect(fabian.getByText(/Commits:/i).parentElement).toHaveTextContent("Commits: 10");
    expect(fabian.getByText(/Issues:/i).parentElement).toHaveTextContent("Issues: 3");

    expect(leul.getByText(/Commits:/i).parentElement).toHaveTextContent("Commits: 5");
    expect(leul.getByText(/Issues:/i).parentElement).toHaveTextContent("Issues: 6");

    expect(sehej.getByText(/Commits:/i).parentElement).toHaveTextContent("Commits: 8");
    expect(sehej.getByText(/Issues:/i).parentElement).toHaveTextContent("Issues: 4");

  });
});

